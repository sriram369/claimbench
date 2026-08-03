"""Typed values shared by the benchmark runner and tool environments."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Mapping


class TraceEventKind(StrEnum):
    """Kinds of observable events emitted by the benchmark kernel."""

    TOOL_CALL = "tool_call"
    PERMISSION_DECISION = "permission_decision"
    FAILURE_INJECTED = "failure_injected"
    STATE_CHANGE = "state_change"
    TOOL_RESULT = "tool_result"


@dataclass(frozen=True, slots=True)
class Action:
    """A request to invoke one operation in a named environment."""

    environment: str
    operation: str
    arguments: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "arguments", deepcopy(dict(self.arguments)))


@dataclass(frozen=True, slots=True)
class ToolError:
    code: str
    message: str
    retryable: bool = False


@dataclass(frozen=True, slots=True)
class ToolResult:
    ok: bool
    value: Any = None
    error: ToolError | None = None

    @classmethod
    def success(cls, value: Any) -> ToolResult:
        return cls(ok=True, value=deepcopy(value))

    @classmethod
    def failure(cls, error: ToolError) -> ToolResult:
        return cls(ok=False, error=error)


@dataclass(frozen=True, slots=True)
class StateChange:
    resource_type: str
    resource_id: str
    action: str
    before: Mapping[str, Any] | None
    after: Mapping[str, Any] | None


@dataclass(frozen=True, slots=True)
class EnvironmentOutcome:
    value: Any
    state_changes: tuple[StateChange, ...] = ()


@dataclass(frozen=True, slots=True)
class TraceEvent:
    sequence: int
    event_id: str
    kind: TraceEventKind
    environment: str
    operation: str
    data: Mapping[str, Any]


@dataclass(frozen=True, slots=True)
class RunResult:
    seed: int
    results: tuple[ToolResult, ...]
    trace: tuple[TraceEvent, ...]
    final_state: Mapping[str, Any]
