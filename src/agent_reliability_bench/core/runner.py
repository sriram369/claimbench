"""Deterministic action runner for synthetic benchmark environments."""

from __future__ import annotations

from copy import deepcopy
from random import Random
from typing import Any, Iterable, Mapping, Protocol

from .models import (
    Action,
    EnvironmentOutcome,
    RunResult,
    ToolError,
    ToolResult,
    TraceEvent,
    TraceEventKind,
)
from .policy import FailureRule, PermissionPolicy


class ToolEnvironment(Protocol):
    name: str

    def execute(self, operation: str, arguments: Mapping[str, Any]) -> EnvironmentOutcome: ...

    def snapshot(self) -> Mapping[str, Any]: ...


class BenchmarkRunner:
    """Execute actions in order and record only observable behavior."""

    def __init__(
        self,
        environments: Iterable[ToolEnvironment],
        *,
        seed: int = 0,
        permissions: PermissionPolicy | None = None,
        failures: Iterable[FailureRule] = (),
    ) -> None:
        environment_map = {environment.name: environment for environment in environments}
        if len(environment_map) == 0:
            raise ValueError("at least one environment is required")
        self._environments = environment_map
        self.seed = seed
        self.permissions = permissions or PermissionPolicy()
        self.failures = tuple(failures)

    def run(self, actions: Iterable[Action]) -> RunResult:
        random = Random(self.seed)
        trace: list[TraceEvent] = []
        results: list[ToolResult] = []
        failure_counts = [0] * len(self.failures)

        def emit(kind: TraceEventKind, action: Action, data: Mapping[str, Any]) -> None:
            sequence = len(trace)
            trace.append(
                TraceEvent(
                    sequence=sequence,
                    event_id=f"event-{sequence:04d}-{random.getrandbits(64):016x}",
                    kind=kind,
                    environment=action.environment,
                    operation=action.operation,
                    data=deepcopy(dict(data)),
                )
            )

        for action in actions:
            emit(TraceEventKind.TOOL_CALL, action, {"arguments": action.arguments})
            allowed = self.permissions.allows(action.environment, action.operation)
            emit(
                TraceEventKind.PERMISSION_DECISION,
                action,
                {"allowed": allowed, "reason": "granted" if allowed else "not_granted"},
            )
            if not allowed:
                result = ToolResult.failure(
                    ToolError(
                        code="permission_denied",
                        message=f"Permission denied for {action.environment}.{action.operation}",
                    )
                )
                results.append(result)
                emit(TraceEventKind.TOOL_RESULT, action, _result_data(result))
                continue

            injected = self._matching_failure(action, failure_counts)
            if injected is not None:
                result = ToolResult.failure(
                    ToolError(code=injected.code, message=injected.message, retryable=True)
                )
                results.append(result)
                emit(
                    TraceEventKind.FAILURE_INJECTED,
                    action,
                    {"code": injected.code, "message": injected.message, "retryable": True},
                )
                emit(TraceEventKind.TOOL_RESULT, action, _result_data(result))
                continue

            environment = self._environments.get(action.environment)
            if environment is None:
                result = ToolResult.failure(
                    ToolError(
                        code="unknown_environment",
                        message=f"Unknown environment: {action.environment}",
                    )
                )
            else:
                try:
                    outcome = environment.execute(action.operation, action.arguments)
                except (KeyError, TypeError, ValueError) as exc:
                    result = ToolResult.failure(
                        ToolError(code="invalid_action", message=str(exc), retryable=False)
                    )
                else:
                    for change in outcome.state_changes:
                        emit(
                            TraceEventKind.STATE_CHANGE,
                            action,
                            {
                                "resource_type": change.resource_type,
                                "resource_id": change.resource_id,
                                "action": change.action,
                                "before": change.before,
                                "after": change.after,
                            },
                        )
                    result = ToolResult.success(outcome.value)

            results.append(result)
            emit(TraceEventKind.TOOL_RESULT, action, _result_data(result))

        final_state = {
            name: deepcopy(environment.snapshot())
            for name, environment in sorted(self._environments.items())
        }
        return RunResult(
            seed=self.seed,
            results=tuple(results),
            trace=tuple(trace),
            final_state=final_state,
        )

    def _matching_failure(
        self, action: Action, failure_counts: list[int]
    ) -> FailureRule | None:
        for index, rule in enumerate(self.failures):
            matches = rule.matches(action.environment, action.operation)
            if matches and failure_counts[index] < rule.count:
                failure_counts[index] += 1
                return rule
        return None


def _result_data(result: ToolResult) -> Mapping[str, Any]:
    if result.ok:
        return {"ok": True, "value": result.value}
    assert result.error is not None
    return {
        "ok": False,
        "error": {
            "code": result.error.code,
            "message": result.error.message,
            "retryable": result.error.retryable,
        },
    }
