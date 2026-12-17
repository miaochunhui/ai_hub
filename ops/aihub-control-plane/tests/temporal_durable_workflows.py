"""Workflow and activity definitions for ``test_temporal_durable.py``.

Imported only by the Temporal Python 3.12 venv child/driver processes (never by
the system-Python unittest discovery process, which has no ``temporalio``).
Everything here runs against the local Temporal dev server + SQLite, with no
network, Docker, Postgres or real credentials.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import time
from datetime import timedelta
from typing import Any

from temporalio import activity, workflow
from temporalio.common import RetryPolicy
from temporalio.exceptions import ApplicationError

TASK_QUEUE = "aihub-temporal-durable"

WORKFLOW_TIMER = "DurableTimerActivityWorkflow"
WORKFLOW_APPROVAL = "DurableApprovalWorkflow"
WORKFLOW_RETRY = "DurableRetryActivityWorkflow"


def action_fingerprint(approval_key: str, action: str) -> str:
    """Deterministic action fingerprint binding an approval to key+action."""
    body = json.dumps(
        {"approval_key": approval_key, "action": action},
        sort_keys=True,
        separators=(",", ":"),
    )
    return "sha256:" + hashlib.sha256(body.encode("utf-8")).hexdigest()


@activity.defn(name="durable_step")
async def durable_step(payload: dict[str, Any]) -> dict[str, Any]:
    """Activity that records every invocation to a marker file (durable side effect)."""
    info = activity.info()
    record = {
        "action": payload.get("action"),
        "attempt": info.attempt,
        "activity_id": info.activity_id,
        "worker_pid": os.getpid(),
        "time": time.time(),
    }
    marker_path = payload.get("marker_path")
    if marker_path:
        with open(marker_path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
    mode = payload.get("mode", "ok")
    if mode == "fail_once":
        if info.attempt <= int(payload.get("fail_attempts", 1)):
            raise ApplicationError(
                f"transient-activity-failure-attempt-{info.attempt}",
                non_retryable=False,
            )
    elif mode == "heartbeat_until_killed":
        if info.attempt == 1:
            deadline = time.monotonic() + 120.0
            while time.monotonic() < deadline:
                activity.heartbeat({"attempt": info.attempt, "worker_pid": os.getpid()})
                await asyncio.sleep(0.1)
            raise ApplicationError("heartbeat_activity_not_killed", non_retryable=True)
    return record


@workflow.defn(name=WORKFLOW_TIMER)
class TimerActivityWorkflow:
    """Durable timer followed by one activity; exposes a ``phase`` query."""

    def __init__(self) -> None:
        self._phase = "starting"

    @workflow.query(name="phase")
    def phase(self) -> str:
        return self._phase

    @workflow.run
    async def run(self, timer_seconds: float, action: str, marker_path: str) -> dict[str, Any]:
        self._phase = "timer"
        await workflow.sleep(timedelta(seconds=float(timer_seconds)))
        self._phase = "activity"
        result = await workflow.execute_activity(
            durable_step,
            {"action": action, "marker_path": marker_path},
            start_to_close_timeout=timedelta(seconds=10),
        )
        self._phase = "completed"
        return result


@workflow.defn(name=WORKFLOW_APPROVAL)
class ApprovalWorkflow:
    """Waits for an approval signal plus a finalize signal before acting.

    ``finalize`` exists so tests can deterministically inject conflicting
    signals and assert the first decision wins before the workflow proceeds.
    """

    def __init__(self) -> None:
        self._approval_key = ""
        self._expected_fingerprint = ""
        self._decision: str | None = None
        self._finalized = False
        self._signals = 0
        self._invalid_signals = 0
        self._conflicts = 0
        self._phase = "starting"

    @workflow.signal(name="approval_decision")
    def approval_decision(self, payload: dict[str, Any]) -> None:
        self._signals += 1
        decision = payload.get("decision")
        if (
            payload.get("approval_key") != self._approval_key
            or payload.get("fingerprint") != self._expected_fingerprint
            or decision not in ("approved", "rejected")
        ):
            self._invalid_signals += 1
            return
        if self._decision is None:
            self._decision = decision
        elif self._decision != decision:
            self._conflicts += 1

    @workflow.signal(name="finalize")
    def finalize(self, payload: dict[str, Any]) -> None:
        if payload.get("approval_key") == self._approval_key:
            self._finalized = True

    @workflow.query(name="approval_state")
    def approval_state(self) -> dict[str, Any]:
        return {
            "phase": self._phase,
            "decision": self._decision,
            "finalized": self._finalized,
            "signals": self._signals,
            "invalid_signals": self._invalid_signals,
            "conflicts": self._conflicts,
        }

    @workflow.run
    async def run(
        self,
        approval_key: str,
        expected_fingerprint: str,
        action: str,
        marker_path: str,
    ) -> dict[str, Any]:
        self._approval_key = approval_key
        self._expected_fingerprint = expected_fingerprint
        self._phase = "waiting"
        await workflow.wait_condition(lambda: self._decision is not None)
        self._phase = "decided"
        await workflow.wait_condition(lambda: self._finalized)
        if self._decision == "rejected":
            self._phase = "rejected"
            raise ApplicationError(f"approval_rejected:{approval_key}", non_retryable=True)
        self._phase = "activity"
        result = await workflow.execute_activity(
            durable_step,
            {"action": action, "marker_path": marker_path},
            start_to_close_timeout=timedelta(seconds=10),
        )
        self._phase = "completed"
        return result


@workflow.defn(name=WORKFLOW_RETRY)
class RetryActivityWorkflow:
    """Runs the activity with a configurable Temporal retry policy."""

    @workflow.run
    async def run(self, payload: dict[str, Any], retry: dict[str, Any]) -> dict[str, Any]:
        return await workflow.execute_activity(
            durable_step,
            payload,
            start_to_close_timeout=timedelta(seconds=15),
            heartbeat_timeout=timedelta(seconds=float(retry.get("heartbeat_timeout_s", 15.0))),
            retry_policy=RetryPolicy(
                initial_interval=timedelta(seconds=float(retry.get("initial_interval_s", 0.5))),
                backoff_coefficient=float(retry.get("backoff_coefficient", 1.0)),
                maximum_interval=timedelta(seconds=float(retry.get("maximum_interval_s", 1.0))),
                maximum_attempts=int(retry.get("maximum_attempts", 3)),
            ),
        )


WORKFLOWS = [TimerActivityWorkflow, ApprovalWorkflow, RetryActivityWorkflow]
ACTIVITIES = [durable_step]
