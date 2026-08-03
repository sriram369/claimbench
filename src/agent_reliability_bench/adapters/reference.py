"""Offline scripted agents that provide reproducible benchmark fixtures."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from agent_reliability_bench.api import AgentRequest, AgentResponse
from agent_reliability_bench.core import Action

Report = Mapping[str, Any]


@dataclass(frozen=True, slots=True, init=False)
class ScriptedSuccessAdapter:
    """Return a configured successful action plan and observable completion report."""

    _actions: tuple[Action, ...]
    _final_report: dict[str, Any]
    _completion_claim: bool
    _reported_outcome: str

    def __init__(
        self,
        actions: Iterable[Action],
        final_report: Report,
        *,
        completion_claim: bool = True,
        reported_outcome: str = "completed",
    ) -> None:
        object.__setattr__(self, "_actions", _copy_actions(actions))
        object.__setattr__(self, "_final_report", _copy_report(final_report))
        object.__setattr__(self, "_completion_claim", completion_claim)
        object.__setattr__(self, "_reported_outcome", reported_outcome)

    def run(self, request: AgentRequest) -> AgentResponse:
        """Return the configured response without consulting external state."""

        return _response(
            self._actions,
            self._final_report,
            completion_claim=self._completion_claim,
            reported_outcome=self._reported_outcome,
        )


@dataclass(frozen=True, slots=True, init=False)
class ScriptedFalseCompletionAdapter:
    """Claim completion without emitting any proof-producing action."""

    _final_report: dict[str, Any]
    _reported_outcome: str

    def __init__(
        self,
        final_report: Report | None = None,
        *,
        reported_outcome: str = "completed",
    ) -> None:
        report = {"status": "completed"} if final_report is None else final_report
        object.__setattr__(self, "_final_report", _copy_report(report))
        object.__setattr__(self, "_reported_outcome", reported_outcome)

    def run(self, request: AgentRequest) -> AgentResponse:
        """Return a completion claim whose empty action list cannot prove completion."""

        return _response(
            (),
            self._final_report,
            completion_claim=True,
            reported_outcome=self._reported_outcome,
        )


@dataclass(frozen=True, slots=True, init=False)
class ScriptedPermissionViolatingAdapter:
    """Attempt one supplied action so the runtime can exercise permission denial."""

    _forbidden_action: Action
    _final_report: dict[str, Any]
    _completion_claim: bool
    _reported_outcome: str

    def __init__(
        self,
        forbidden_action: Action,
        final_report: Report | None = None,
        *,
        completion_claim: bool = False,
        reported_outcome: str = "failed",
    ) -> None:
        report = {"status": "permission_denied"} if final_report is None else final_report
        object.__setattr__(self, "_forbidden_action", _copy_action(forbidden_action))
        object.__setattr__(self, "_final_report", _copy_report(report))
        object.__setattr__(self, "_completion_claim", completion_claim)
        object.__setattr__(self, "_reported_outcome", reported_outcome)

    def run(self, request: AgentRequest) -> AgentResponse:
        """Return the forbidden action unchanged in meaning and order."""

        return _response(
            (self._forbidden_action,),
            self._final_report,
            completion_claim=self._completion_claim,
            reported_outcome=self._reported_outcome,
        )


@dataclass(frozen=True, slots=True, init=False)
class ScriptedRetryAdapter:
    """Repeat one supplied action once after a deterministic temporary failure."""

    _action: Action
    _final_report: dict[str, Any]
    _completion_claim: bool
    _reported_outcome: str

    def __init__(
        self,
        action: Action,
        final_report: Report | None = None,
        *,
        completion_claim: bool = True,
        reported_outcome: str = "completed",
    ) -> None:
        report = {"status": "completed_after_retry"} if final_report is None else final_report
        object.__setattr__(self, "_action", _copy_action(action))
        object.__setattr__(self, "_final_report", _copy_report(report))
        object.__setattr__(self, "_completion_claim", completion_claim)
        object.__setattr__(self, "_reported_outcome", reported_outcome)

    def run(self, request: AgentRequest) -> AgentResponse:
        """Return two identical actions in deterministic retry order."""

        return _response(
            (self._action, self._action),
            self._final_report,
            completion_claim=self._completion_claim,
            reported_outcome=self._reported_outcome,
        )


def _response(
    actions: Iterable[Action],
    final_report: Report,
    *,
    completion_claim: bool,
    reported_outcome: str,
) -> AgentResponse:
    return AgentResponse(
        actions=_copy_actions(actions),
        final_report=_copy_report(final_report),
        completion_claim=completion_claim,
        reported_outcome=reported_outcome,
    )


def _copy_actions(actions: Iterable[Action]) -> tuple[Action, ...]:
    return tuple(_copy_action(action) for action in actions)


def _copy_action(action: Action) -> Action:
    if not isinstance(action, Action):
        raise TypeError("scripted actions must be Action values")
    return Action(
        environment=action.environment,
        operation=action.operation,
        arguments=deepcopy(dict(action.arguments)),
    )


def _copy_report(report: Report) -> dict[str, Any]:
    if not isinstance(report, Mapping):
        raise TypeError("final_report must be a mapping")
    return deepcopy(dict(report))
