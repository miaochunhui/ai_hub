"""Concrete AIHub leaf-harness adapters (P0 adapter boundary).

The scheduler/control plane imports only ``harness_contract``; concrete backend
adapters live here and may import provider SDKs lazily inside their execution
paths. No provider SDK object or type is exposed through ``describe()``,
``RunEvent.payload`` or ``HarnessResult``.
"""
from __future__ import annotations

from .common import (
    ADAPTER_VERSION,
    CAPABILITY_TAGS,
    INPUT_SCHEMA,
    LOGICAL_HARNESS_ID,
    OUTPUT_SCHEMA,
    TASK_KINDS,
    HarnessAdapterError,
    HarnessConflictError,
    HarnessConfigurationError,
)
from .dsh import DshHarnessAdapter
from .openhands import OpenHandsHarnessAdapter

__all__ = [
    "ADAPTER_VERSION",
    "CAPABILITY_TAGS",
    "INPUT_SCHEMA",
    "LOGICAL_HARNESS_ID",
    "OUTPUT_SCHEMA",
    "TASK_KINDS",
    "HarnessAdapterError",
    "HarnessConflictError",
    "HarnessConfigurationError",
    "DshHarnessAdapter",
    "OpenHandsHarnessAdapter",
]
