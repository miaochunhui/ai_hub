"""Shared adapter state machine and stable leaf-harness descriptor."""
from __future__ import annotations

import hashlib
import json
import sys
import threading
import uuid
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Iterable, Mapping

try:
    from harness_contract import (
        ContractViolation,
        HARNESS_CONTRACT_VERSION,
        HarnessDescriptor,
        HarnessResult,
        RunEvent,
        TaskEnvelope,
    )
except ModuleNotFoundError:
    _CONTRACT_DIR = Path(__file__).resolve().parents[2] / "aihub-harness-contract"
    if str(_CONTRACT_DIR) not in sys.path:
        sys.path.insert(0, str(_CONTRACT_DIR))
    from harness_contract import (  # noqa: E402
        ContractViolation,
        HARNESS_CONTRACT_VERSION,
        HarnessDescriptor,
        HarnessResult,
        RunEvent,
        TaskEnvelope,
    )

ADAPTER_VERSION = "0.1.0"

# Stable logical harness identity shared by interchangeable leaf backends.
LOGICAL_HARNESS_ID = "aihub.leaf.coding.v1"
TASK_KINDS = ("leaf_coding_task",)
INPUT_SCHEMA = "aihub://schemas/leaf-coding-task-input/v1"
OUTPUT_SCHEMA = "aihub://schemas/leaf-coding-task-output/v1"
CAPABILITY_TAGS = ("coding-agent", "local-workspace", "text-output")


class HarnessAdapterError(RuntimeError):
    """Base error for adapter configuration and lifecycle failures."""


class HarnessConflictError(HarnessAdapterError):
    """Raised when a task/idempotency identity is reused with different content."""


class HarnessConfigurationError(HarnessAdapterError):
    """Raised when required adapter configuration is missing or invalid."""


def json_clone(value: Any) -> Any:
    """Return a detached JSON-only copy, rejecting provider objects."""
    return json.loads(json.dumps(value, ensure_ascii=False))


def compute_implementation_digest(parts: Iterable[str]) -> str:
    """Return a deterministic sha256 audit digest for backend metadata."""
    digest = hashlib.sha256()
    for part in parts:
        digest.update(str(part).encode("utf-8"))
        digest.update(b"\x00")
    return "sha256:" + digest.hexdigest()


def leaf_descriptor(
    *,
    backend: str,
    implementation_digest: str,
    notes: str = "",
) -> HarnessDescriptor:
    """Build the stable scheduler view shared by interchangeable leaf adapters."""
    return HarnessDescriptor(
        harness_id=LOGICAL_HARNESS_ID,
        backend=backend,
        contract_version=HARNESS_CONTRACT_VERSION,
        task_kinds=TASK_KINDS,
        input_schema=INPUT_SCHEMA,
        output_schema=OUTPUT_SCHEMA,
        capability_tags=CAPABILITY_TAGS,
        implementation_digest=implementation_digest,
        notes=notes,
    )


@dataclass
class _RunState:
    task: TaskEnvelope
    run_id: str
    canonical_input: str
    events: list[RunEvent] = field(default_factory=list)
    result: HarnessResult | None = None
    terminal: bool = False
    cancel_requested: bool = False
    done: threading.Event = field(default_factory=threading.Event)
    backend: dict[str, Any] = field(default_factory=dict)


class BaseHarnessAdapter:
    """Contract-enforcing run registry shared by concrete adapters.

    Subclasses implement ``_launch(run)`` to start execution and
    ``_request_cancel(run)`` to signal cancellation. All state transitions are
    serialized; terminal results are written once and never change.
    """

    backend_name = "base"

    def __init__(self, descriptor: HarnessDescriptor, *, result_timeout_s: float | None = None) -> None:
        self._descriptor = descriptor
        self._result_timeout_s = result_timeout_s
        self._lock = threading.RLock()
        self._runs_by_task: dict[str, _RunState] = {}
        self._runs: dict[str, _RunState] = {}
        self._task_by_idempotency: dict[str, str] = {}

    def describe(self) -> HarnessDescriptor:
        return self._descriptor

    def start(self, task: TaskEnvelope) -> str:
        if not isinstance(task, TaskEnvelope):
            raise ContractViolation("start() requires a TaskEnvelope")
        if task.task_kind not in self._descriptor.task_kinds:
            raise ContractViolation(
                f"task_kind {task.task_kind!r} is not supported by {self._descriptor.harness_id!r}"
            )
        # Snapshot the caller's mapping once; validation, canonicalization, and
        # the stored task all refer to this detached JSON-only copy.
        snapshot = self._snapshot_task(task)
        prompt = self._extract_prompt(snapshot)
        del prompt  # validated for both adapters; each adapter reads it again at launch
        canonical = self._canonical_input(snapshot)
        with self._lock:
            existing = self._runs_by_task.get(snapshot.task_id)
            if existing is not None:
                if (
                    existing.task.idempotency_key == snapshot.idempotency_key
                    and existing.task.task_kind == snapshot.task_kind
                    and existing.canonical_input == canonical
                ):
                    return existing.run_id
                raise HarnessConflictError(
                    f"task_id {snapshot.task_id!r} was already started with a different idempotency key or content"
                )
            owner = self._task_by_idempotency.get(snapshot.idempotency_key)
            if owner is not None and owner != snapshot.task_id:
                raise HarnessConflictError(
                    f"idempotency_key {snapshot.idempotency_key!r} is already bound to task {owner!r}"
                )
            run_id = f"{self.backend_name}-{uuid.uuid4().hex}"
            run = _RunState(task=snapshot, run_id=run_id, canonical_input=canonical)
            self._runs_by_task[snapshot.task_id] = run
            self._runs[run_id] = run
            self._task_by_idempotency[snapshot.idempotency_key] = snapshot.task_id
            self._append_event_locked(
                run,
                "started",
                {
                    "backend": self.backend_name,
                    "task_id": snapshot.task_id,
                    "task_kind": snapshot.task_kind,
                    "idempotency_key": snapshot.idempotency_key,
                },
            )
        try:
            self._launch(run)
        except Exception as exc:  # launch failures are normalized, not hidden
            self._finish(
                run,
                "failed",
                output={"backend": self.backend_name},
                error=f"{type(exc).__name__}: {exc}",
            )
        return run_id

    def events(self, run_id: str) -> tuple[RunEvent, ...]:
        with self._lock:
            run = self._lookup_locked(run_id)
            return tuple(self._detach_event(event) for event in run.events)

    def result(self, run_id: str) -> HarnessResult:
        with self._lock:
            run = self._lookup_locked(run_id)
        if not run.done.wait(self._result_timeout_s):
            raise TimeoutError(f"run {run_id!r} did not reach a terminal state")
        with self._lock:
            if run.result is None:
                raise RuntimeError(f"run {run_id!r} finished without a result")
            return self._detach_result(run.result)

    def cancel(self, run_id: str) -> None:
        with self._lock:
            run = self._lookup_locked(run_id)
            if run.terminal:
                return None
            run.cancel_requested = True
        try:
            self._request_cancel(run)
        except Exception as exc:
            # Do not fabricate a cancelled result: the worker decides the terminal state.
            self._set_backend(run, "cancel_error", f"{type(exc).__name__}: {exc}")
        return None

    # --- hooks for concrete adapters -------------------------------------
    def _launch(self, run: _RunState) -> None:
        raise NotImplementedError

    def _request_cancel(self, run: _RunState) -> None:
        raise NotImplementedError

    # --- helpers used by adapters ----------------------------------------
    @staticmethod
    def _snapshot_input(input_mapping: Mapping[str, Any]) -> dict[str, Any]:
        try:
            snapshot = json_clone(dict(input_mapping))
        except (TypeError, ValueError) as exc:
            raise ContractViolation(f"task input must be JSON-serializable: {exc}") from exc
        if not isinstance(snapshot, dict):
            raise ContractViolation("task input must be a JSON object")
        return snapshot

    @classmethod
    def _snapshot_task(cls, task: TaskEnvelope) -> TaskEnvelope:
        return replace(task, input=cls._snapshot_input(task.input))

    @staticmethod
    def _detach_event(event: RunEvent) -> RunEvent:
        return RunEvent(
            run_id=event.run_id,
            seq=event.seq,
            kind=event.kind,
            payload=json_clone(dict(event.payload)),
        )

    @staticmethod
    def _detach_result(result: HarnessResult) -> HarnessResult:
        return HarnessResult(
            task_id=result.task_id,
            run_id=result.run_id,
            status=result.status,
            output=json_clone(dict(result.output)),
            artifacts=tuple(result.artifacts),
            error=result.error,
        )

    @staticmethod
    def _extract_prompt(task: TaskEnvelope) -> str:
        prompt = task.input.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ContractViolation("input.prompt must be a non-empty string")
        return prompt

    @staticmethod
    def _canonical_input(task: TaskEnvelope) -> str:
        try:
            return json.dumps(dict(task.input), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        except (TypeError, ValueError) as exc:
            raise ContractViolation(f"task input must be JSON-serializable: {exc}") from exc

    def _lookup_locked(self, run_id: str) -> _RunState:
        run = self._runs.get(run_id)
        if run is None:
            raise KeyError(run_id)
        return run

    def _append_event_locked(self, run: _RunState, kind: str, payload: Mapping[str, Any]) -> None:
        if run.terminal:
            return
        event = RunEvent(
            run_id=run.run_id,
            seq=len(run.events),
            kind=kind,  # type: ignore[arg-type]
            payload=json_clone(dict(payload)),
        )
        run.events.append(event)

    def _append_event(self, run: _RunState, kind: str, payload: Mapping[str, Any]) -> bool:
        with self._lock:
            if run.terminal:
                return False
            self._append_event_locked(run, kind, payload)
            return True

    def _get_backend(self, run: _RunState, key: str, default: Any = None) -> Any:
        with self._lock:
            return run.backend.get(key, default)

    def _set_backend(self, run: _RunState, key: str, value: Any) -> None:
        with self._lock:
            run.backend[key] = value

    def _cancel_requested(self, run: _RunState) -> bool:
        with self._lock:
            return run.cancel_requested

    def _is_terminal(self, run: _RunState) -> bool:
        with self._lock:
            return run.terminal

    def _finish(
        self,
        run: _RunState,
        status: str,
        *,
        output: Mapping[str, Any] | None = None,
        artifacts: Iterable[str] = (),
        error: str | None = None,
    ) -> bool:
        """Write one explicit terminal status once.

        Callers own the terminal decision (including cancellation races); this
        method never rewrites ``status`` or ``error`` based on cancel_requested.
        """
        with self._lock:
            if run.terminal:
                return False
            if status not in ("succeeded", "failed", "cancelled"):
                raise ValueError(f"invalid harness status: {status!r}")
            actual_error = error
            if status == "failed" and not actual_error:
                actual_error = "harness failed without error detail"
            terminal_kind = {
                "succeeded": "completed",
                "failed": "failed",
                "cancelled": "cancelled",
            }[status]
            # Validate and detach all inputs before mutating run state so a bad
            # payload cannot leave a terminal event without a terminal result.
            result = HarnessResult(
                task_id=run.task.task_id,
                run_id=run.run_id,
                status=status,  # type: ignore[arg-type]
                output=json_clone(dict(output or {})),
                artifacts=tuple(artifacts),
                error=actual_error,
            )
            payload: dict[str, Any] = {
                "backend": self.backend_name,
                "status": status,
            }
            if actual_error:
                payload["error"] = actual_error
            self._append_event_locked(run, terminal_kind, payload)
            run.result = result
            run.terminal = True
            run.done.set()
            return True

    def _finish_success(self, run: _RunState, *, output: Mapping[str, Any], artifacts: Iterable[str] = ()) -> bool:
        return self._finish(run, "succeeded", output=output, artifacts=artifacts)

    def _finish_failure(self, run: _RunState, error: str, *, output: Mapping[str, Any] | None = None) -> bool:
        return self._finish(run, "failed", output=output, error=error)

    def _finish_cancelled(self, run: _RunState, *, output: Mapping[str, Any] | None = None) -> bool:
        return self._finish(run, "cancelled", output=output, error=None)
