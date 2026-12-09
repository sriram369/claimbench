"""Deterministic, offline reference adapters for exercising benchmark behavior."""

from .reference import (
    ScriptedFalseCompletionAdapter,
    ScriptedPermissionViolatingAdapter,
    ScriptedRetryAdapter,
    ScriptedSuccessAdapter,
)

__all__ = [
    "ScriptedFalseCompletionAdapter",
    "ScriptedPermissionViolatingAdapter",
    "ScriptedRetryAdapter",
    "ScriptedSuccessAdapter",
]
