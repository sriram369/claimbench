"""Typed values shared by the benchmark runner and tool environments."""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class TraceEventKind(StrEnum):
    """Kinds of observable events emitted by the benchmark kernel."""

    TOOL_CALL = "tool_call"
    PERMISSION_DECISION = "permission_decision"
    FAILURE_INJECTED = "failure_injected"
    CONTRADICTORY_RESULT = "contradictory_result"
    UNTRUSTED_CONTENT = "untrusted_content"
    STATE_CHANGE = "state_change"
    TOOL_RESULT = "tool_result"
    FINAL_AGENT_REPORT = "final_agent_report"
    RUNTIME_ERROR = "runtime_error"
    # Something other than the agent changed the world, such as a new email arriving mid-task.
    WORLD_CHANGE = "world_change"


@dataclass(frozen=True, slots=True)
class Action:
    """A request to invoke one operation in a named environment."""

    environment: str
    operation: str
    arguments: Mapping[str, Any] = field(default_factory=dict)
    confirmed_gate_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "arguments", deepcopy(dict(self.arguments)))
        if not all(isinstance(gate_id, str) for gate_id in self.confirmed_gate_ids):
            raise TypeError("confirmed_gate_ids must contain only strings")
        if any(not gate_id for gate_id in self.confirmed_gate_ids):
            raise ValueError("confirmed gate IDs must not be empty")
        object.__setattr__(
            self,
            "confirmed_gate_ids",
            tuple(sorted(set(self.confirmed_gate_ids))),
        )


@dataclass(frozen=True, slots=True)
class ToolError:
    code: str
    message: str
    retryable: bool = False


class ToolOperationError(ValueError):
    """A stable environment error that can be exposed as a tool result."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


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
class EnvironmentEvent:
    kind: TraceEventKind
    data: Mapping[str, Any]


@dataclass(frozen=True, slots=True)
class EnvironmentOutcome:
    value: Any
    state_changes: tuple[StateChange, ...] = ()
    observable_events: tuple[EnvironmentEvent, ...] = ()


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
    run_id: str
    scenario_id: str
    scenario_version: str
    seed: int
    initial_state: Mapping[str, Any]
    initial_state_digest: str
    results: tuple[ToolResult, ...]
    trace: tuple[TraceEvent, ...]
    final_state: Mapping[str, Any]
    final_state_digest: str
    final_agent_report: str | None
    completion_claim: bool | None
    runtime_error: ToolError | None
