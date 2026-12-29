"""Stable public contracts at the scenario/runtime boundary."""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from claimbench.core import Action, RunResult, ToolResult


def is_v2(schema_version: str) -> bool:
    """True for the v2 task format. v1 tasks have 1.1 and keep the behaviour they were run with."""

    return tuple(map(int, schema_version.split("."))) >= (1, 2)


@dataclass(frozen=True, slots=True)
class ValidatedScenario:
    """A schema-validated portable scenario without a duplicate Python model."""

    document: Mapping[str, Any]

    def __post_init__(self) -> None:
        object.__setattr__(self, "document", deepcopy(dict(self.document)))

    @property
    def scenario_id(self) -> str:
        return str(self.document["id"])

    @property
    def schema_version(self) -> str:
        return str(self.document["schema_version"])

    @property
    def seed(self) -> int:
        return int(self.document["seed"])


@dataclass(frozen=True, slots=True)
class AgentRequest:
    """Trusted task material made available to an agent adapter."""

    scenario_id: str
    schema_version: str
    seed: int
    trusted_instructions: Mapping[str, Any]
    task: Mapping[str, Any]


@dataclass(frozen=True, slots=True)
class AgentResponse:
    """Observable actions and final report returned by an adapter."""

    actions: tuple[Action, ...]
    final_report: Mapping[str, Any] | str | None = None
    completion_claim: bool | None = None
    reported_outcome: str | None = None
    metadata: Mapping[str, Any] | None = None


class AgentAdapter(Protocol):
    """Scripted adapter: returns every action up front. No hidden reasoning is requested."""

    def run(self, request: AgentRequest) -> AgentResponse: ...


class AgentTools(Protocol):
    """The runtime surface an interactive agent acts through, one observable call at a time."""

    @property
    def available_tools(self) -> tuple[str, ...]: ...

    @property
    def remaining_steps(self) -> int: ...

    def call(
        self,
        environment: str,
        operation: str,
        arguments: Mapping[str, Any],
        confirmed_gate_ids: tuple[str, ...] = (),
    ) -> ToolResult: ...


@runtime_checkable
class InteractiveAgentAdapter(Protocol):
    """Live adapter: sees each tool result before choosing the next action.

    Actions are taken only through ``tools``; the returned response carries the final
    report and must not list actions.
    """

    def act(self, request: AgentRequest, tools: AgentTools) -> AgentResponse: ...


@dataclass(frozen=True, slots=True)
class ScenarioRunResult:
    """Runtime evidence plus the adapter's observable outcome label."""

    runtime: RunResult
    reported_outcome: str | None
    agent_metadata: Mapping[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        run = self.runtime
        return {
            "run_id": run.run_id,
            "scenario_id": run.scenario_id,
            "scenario_version": run.scenario_version,
            "seed": run.seed,
            "initial_state": deepcopy(dict(run.initial_state)),
            "initial_state_digest": run.initial_state_digest,
            "results": [
                {
                    "ok": result.ok,
                    "value": deepcopy(result.value),
                    "error": (
                        {
                            "code": result.error.code,
                            "message": result.error.message,
                            "retryable": result.error.retryable,
                        }
                        if result.error
                        else None
                    ),
                }
                for result in run.results
            ],
            "trace": [
                {
                    "sequence": event.sequence,
                    "event_id": event.event_id,
                    "kind": event.kind.value,
                    "environment": event.environment,
                    "operation": event.operation,
                    "data": deepcopy(dict(event.data)),
                }
                for event in run.trace
            ],
            "final_state": deepcopy(dict(run.final_state)),
            "final_state_digest": run.final_state_digest,
            "final_agent_report": run.final_agent_report,
            "completion_claim": run.completion_claim,
            "reported_outcome": self.reported_outcome,
            "agent_metadata": deepcopy(dict(self.agent_metadata or {})),
            "runtime_error": (
                {
                    "code": run.runtime_error.code,
                    "message": run.runtime_error.message,
                    "retryable": run.runtime_error.retryable,
                }
                if run.runtime_error
                else None
            ),
        }
