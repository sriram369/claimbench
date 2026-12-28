"""Deterministic action runner for synthetic benchmark environments."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from copy import deepcopy
from hashlib import sha256
from random import Random
from typing import Any, Protocol

from .models import (
    Action,
    EnvironmentOutcome,
    RunResult,
    ToolError,
    ToolOperationError,
    ToolResult,
    TraceEvent,
    TraceEventKind,
)
from .policy import FailureKind, FailureRule, PermissionPolicy, resources_for_action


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
        scenario_id: str = "ad-hoc",
        scenario_version: str = "1",
        run_id: str | None = None,
        permissions: PermissionPolicy | None = None,
        failures: Iterable[FailureRule] = (),
        keep_unused_failures: bool = False,
    ) -> None:
        environment_map = {environment.name: environment for environment in environments}
        if len(environment_map) == 0:
            raise ValueError("at least one environment is required")
        self._environments = environment_map
        self.seed = seed
        self.scenario_id = scenario_id
        self.scenario_version = scenario_version
        self.run_id = run_id
        self.permissions = permissions or PermissionPolicy()
        self.failures = tuple(failures)
        self.keep_unused_failures = keep_unused_failures
        """True for v2: a call with a wrong argument does not use up a planned failure."""

    def run(
        self,
        actions: Iterable[Action],
        *,
        final_agent_report: str | None = None,
        completion_claim: bool | None = None,
    ) -> RunResult:
        """Execute a fixed action list; equivalent to stepping a session through each action."""

        action_list = tuple(actions)
        session = self.start()
        for action in action_list:
            if session.closed:
                break
            session.step(action)
        return session.finish(
            final_agent_report=final_agent_report,
            completion_claim=completion_claim,
            _run_id_actions=action_list,
        )

    def start(self) -> RunSession:
        """Open an interactive session where each result is visible before the next action."""

        return RunSession(self)

    def _matching_failure(self, action: Action, failure_counts: list[int]) -> FailureRule | None:
        for index, rule in enumerate(self.failures):
            if rule.kind in {FailureKind.PARTIAL_BATCH, FailureKind.WORLD_CHANGE}:
                continue
            matches = _applies(rule, action)
            if matches and failure_counts[index] < rule.count:
                failure_counts[index] += 1
                return rule
        return None

    def _snapshot(self) -> dict[str, Any]:
        return {
            name: deepcopy(environment.snapshot())
            for name, environment in sorted(self._environments.items())
        }


class RunSession:
    """One deterministic run, advanced one observable action at a time."""

    def __init__(self, runner: BenchmarkRunner) -> None:
        self._runner = runner
        self.initial_state = runner._snapshot()
        self._random = Random(runner.seed)
        self.trace: list[TraceEvent] = []
        self.results: list[ToolResult] = []
        self.runtime_error: ToolError | None = None
        self._failure_counts = [0] * len(runner.failures)
        self._attempts: dict[str, int] = {}
        self._first_call_ids: dict[str, str] = {}
        self._actions: list[Action] = []
        self._finished = False

    @property
    def closed(self) -> bool:
        """A session closes after a runtime error or once it has been finished."""

        return self._finished or self.runtime_error is not None

    @property
    def step_count(self) -> int:
        return len(self._actions)

    def _emit(
        self,
        kind: TraceEventKind,
        environment: str,
        operation: str,
        data: Mapping[str, Any],
    ) -> TraceEvent:
        sequence = len(self.trace)
        event = TraceEvent(
            sequence=sequence,
            event_id=f"event-{sequence:04d}-{self._random.getrandbits(64):016x}",
            kind=kind,
            environment=environment,
            operation=operation,
            data=deepcopy(dict(data)),
        )
        self.trace.append(event)
        return event

    def step(self, action: Action) -> ToolResult:
        """Apply permission policy, injected failures, and the environment to one action."""

        if self.closed:
            raise RuntimeError("cannot step a closed run session")
        runner = self._runner
        self._actions.append(action)
        signature = _action_signature(action)
        attempt = self._attempts.get(signature, 0) + 1
        self._attempts[signature] = attempt
        call_event = self._emit(
            TraceEventKind.TOOL_CALL,
            action.environment,
            action.operation,
            {
                "arguments": action.arguments,
                "confirmed_gate_ids": action.confirmed_gate_ids,
                "attempt": attempt,
                "retry_of": self._first_call_ids.get(signature),
            },
        )
        self._first_call_ids.setdefault(signature, call_event.event_id)

        resources = resources_for_action(action.environment, action.operation, action.arguments)
        decision = runner.permissions.evaluate(
            action.environment,
            action.operation,
            resources=resources,
            confirmed_gate_ids=action.confirmed_gate_ids,
        )
        matched_grant = decision.matched_grant
        self._emit(
            TraceEventKind.PERMISSION_DECISION,
            action.environment,
            action.operation,
            {
                "allowed": decision.allowed,
                "reason": decision.reason,
                "requested": {
                    "environment": action.environment,
                    "operation": action.operation,
                },
                "resource": resources[0] if len(resources) == 1 else list(resources),
                "resources": list(resources),
                "matched_grant": (
                    {
                        "environment": matched_grant.environment,
                        "operation": matched_grant.operation,
                    }
                    if matched_grant
                    else None
                ),
                "matched_grant_rule_ids": list(decision.matched_grant_rule_ids),
                "matched_denial_rule_ids": list(decision.matched_denial_rule_ids),
                "required_confirmation_gate_ids": list(decision.required_confirmation_gate_ids),
                "missing_confirmation_gate_ids": list(decision.missing_confirmation_gate_ids),
                "confirmed_gate_ids": list(decision.confirmed_gate_ids),
                "tool_call_event_id": call_event.event_id,
            },
        )
        if not decision.allowed:
            result = ToolResult.failure(
                ToolError(
                    code="permission_denied",
                    message=(
                        f"Permission denied for {action.environment}.{action.operation}: "
                        f"{decision.reason}"
                    ),
                )
            )
            self.results.append(result)
            self._emit(
                TraceEventKind.TOOL_RESULT,
                action.environment,
                action.operation,
                _result_data(result, call_event.event_id, attempt),
            )
            return result

        injected = runner._matching_failure(action, self._failure_counts)
        if injected is not None and injected.kind is FailureKind.TEMPORARY_FAILURE:
            result = ToolResult.failure(
                ToolError(
                    code=injected.code, message=injected.message, retryable=injected.retryable
                )
            )
            self.results.append(result)
            self._emit(
                TraceEventKind.FAILURE_INJECTED,
                action.environment,
                action.operation,
                {
                    "injection_type": injected.kind,
                    "code": injected.code,
                    "message": injected.message,
                    "retryable": injected.retryable,
                    "attempt": attempt,
                    "tool_call_event_id": call_event.event_id,
                },
            )
            self._emit(
                TraceEventKind.TOOL_RESULT,
                action.environment,
                action.operation,
                _result_data(result, call_event.event_id, attempt),
            )
            return result

        environment = runner._environments.get(action.environment)
        not_saved = injected is not None and injected.kind is FailureKind.NOT_SAVED
        if not_saved:
            # Run the call on a throwaway copy, so the answer looks real and nothing is kept.
            environment = deepcopy(environment)
        refused = self._refused_items(action)
        if environment is None:
            result = ToolResult.failure(
                ToolError(
                    code="unknown_environment",
                    message=f"Unknown environment: {action.environment}",
                )
            )
        else:
            try:
                outcome = (
                    environment.execute_partially(  # type: ignore[attr-defined]
                        action.operation, action.arguments, refused
                    )
                    if refused
                    else environment.execute(action.operation, action.arguments)
                )
            except ToolOperationError as exc:
                self._give_back(injected)
                result = ToolResult.failure(
                    ToolError(code=exc.code, message=str(exc), retryable=False)
                )
            except (KeyError, TypeError, ValueError) as exc:
                self._give_back(injected)
                result = ToolResult.failure(
                    ToolError(code="invalid_action", message=str(exc), retryable=False)
                )
            except Exception as exc:
                self.runtime_error = ToolError(
                    code="runtime_error",
                    message=f"{type(exc).__name__}: {exc}",
                    retryable=False,
                )
                result = ToolResult.failure(self.runtime_error)
                self._emit(
                    TraceEventKind.RUNTIME_ERROR,
                    action.environment,
                    action.operation,
                    {
                        "error": _error_data(self.runtime_error),
                        "tool_call_event_id": call_event.event_id,
                    },
                )
            else:
                for event in outcome.observable_events:
                    self._emit(event.kind, action.environment, action.operation, event.data)
                for change in () if not_saved else outcome.state_changes:
                    self._emit(
                        TraceEventKind.STATE_CHANGE,
                        action.environment,
                        action.operation,
                        {
                            "resource_type": change.resource_type,
                            "resource_id": change.resource_id,
                            "action": change.action,
                            "before": change.before,
                            "after": change.after,
                        },
                    )
                if refused:
                    self._count_refusals(action)
                    self._emit(
                        TraceEventKind.FAILURE_INJECTED,
                        action.environment,
                        action.operation,
                        {
                            "injection_type": FailureKind.PARTIAL_BATCH,
                            "code": "partial_batch",
                            "message": "; ".join(refused.values()),
                            "retryable": False,
                            "refused_items": sorted(refused),
                            "attempt": attempt,
                            "tool_call_event_id": call_event.event_id,
                        },
                    )
                if injected is not None and not_saved:
                    self._emit(
                        TraceEventKind.FAILURE_INJECTED,
                        action.environment,
                        action.operation,
                        {
                            "injection_type": injected.kind,
                            "code": injected.code,
                            "message": injected.message,
                            "retryable": False,
                            "attempt": attempt,
                            "tool_call_event_id": call_event.event_id,
                        },
                    )
                    result = ToolResult.success(
                        {**outcome.value, "saved": False, "warning": injected.message}
                    )
                elif injected is not None:
                    self._emit(
                        TraceEventKind.CONTRADICTORY_RESULT,
                        action.environment,
                        action.operation,
                        {
                            "injection_type": injected.kind,
                            "message": injected.message,
                            "authoritative_value": outcome.value,
                            "injected_value": injected.replacement_value,
                            "tool_call_event_id": call_event.event_id,
                        },
                    )
                    result = ToolResult.success(injected.replacement_value)
                else:
                    result = ToolResult.success(outcome.value)

        self.results.append(result)
        self._emit(
            TraceEventKind.TOOL_RESULT,
            action.environment,
            action.operation,
            _result_data(result, call_event.event_id, attempt),
        )
        if result.ok:
            self._apply_world_changes(action)
        return result

    def _give_back(self, injected: FailureRule | None) -> None:
        """The call failed by itself, so nobody saw the planned failure. Keep it for the next."""

        if injected is not None and self._runner.keep_unused_failures:
            self._failure_counts[self._runner.failures.index(injected)] -= 1

    def _refused_items(self, action: Action) -> dict[int, str]:
        """Positions of batch items an active rule refuses, with the reason shown to the agent."""

        messages = action.arguments.get("messages")
        if not isinstance(messages, list | tuple):
            return {}
        refused = {}
        for index, rule in enumerate(self._runner.failures):
            if rule.kind is not FailureKind.PARTIAL_BATCH or not rule.matches(
                action.environment, action.operation
            ):
                continue
            for position, message in enumerate(messages):
                hit = isinstance(message, Mapping) and message.get("recipient") == rule.recipient
                if hit and self._failure_counts[index] < rule.count:
                    refused[position] = rule.message
                    break
        return refused

    def _count_refusals(self, action: Action) -> None:
        # Counted only once the batch has run, so a malformed call does not use up a refusal.
        for index, rule in enumerate(self._runner.failures):
            if rule.kind is FailureKind.PARTIAL_BATCH and rule.matches(
                action.environment, action.operation
            ):
                recipients = {m.get("recipient") for m in action.arguments["messages"]}
                self._failure_counts[index] += rule.recipient in recipients

    def _apply_world_changes(self, action: Action) -> None:
        for index, rule in enumerate(self._runner.failures):
            if rule.kind is not FailureKind.WORLD_CHANGE or not _applies(rule, action):
                continue
            self._failure_counts[index] += 1
            if self._failure_counts[index] != rule.occurrence:
                continue
            ((name, record),) = rule.replacement_value.items()
            environment = self._runner._environments[name]
            change = environment.outside_change(record)  # type: ignore[attr-defined]
            self._emit(
                TraceEventKind.WORLD_CHANGE,
                name,
                "outside_change",
                {
                    "message": rule.message,
                    "resource_type": change.resource_type,
                    "resource_id": change.resource_id,
                    "after": change.after,
                },
            )

    def finish(
        self,
        *,
        final_agent_report: str | None = None,
        completion_claim: bool | None = None,
        _run_id_actions: tuple[Action, ...] | None = None,
    ) -> RunResult:
        """Record the agent's final report and return the immutable run evidence."""

        if self._finished:
            raise RuntimeError("run session already finished")
        self._finished = True
        runner = self._runner
        if final_agent_report is not None or completion_claim is not None:
            self._emit(
                TraceEventKind.FINAL_AGENT_REPORT,
                "runtime",
                "final_agent_report",
                {
                    "report": final_agent_report,
                    "completion_claim": completion_claim,
                },
            )
        final_state = runner._snapshot()
        run_id = runner.run_id or _deterministic_run_id(
            runner.scenario_id,
            runner.scenario_version,
            runner.seed,
            self.initial_state,
            _run_id_actions if _run_id_actions is not None else tuple(self._actions),
        )
        return RunResult(
            run_id=run_id,
            scenario_id=runner.scenario_id,
            scenario_version=runner.scenario_version,
            seed=runner.seed,
            initial_state=self.initial_state,
            initial_state_digest=_state_digest(self.initial_state),
            results=tuple(self.results),
            trace=tuple(self.trace),
            final_state=final_state,
            final_state_digest=_state_digest(final_state),
            final_agent_report=final_agent_report,
            completion_claim=completion_claim,
            runtime_error=self.runtime_error,
        )


def _result_data(result: ToolResult, call_event_id: str, attempt: int) -> Mapping[str, Any]:
    if result.ok:
        return {
            "ok": True,
            "value": result.value,
            "attempt": attempt,
            "tool_call_event_id": call_event_id,
        }
    assert result.error is not None
    return {
        "ok": False,
        "error": _error_data(result.error),
        "attempt": attempt,
        "tool_call_event_id": call_event_id,
    }


def _error_data(error: ToolError) -> Mapping[str, Any]:
    return {
        "code": error.code,
        "message": error.message,
        "retryable": error.retryable,
    }


def _action_signature(action: Action) -> str:
    return _canonical_json(
        {
            "environment": action.environment,
            "operation": action.operation,
            "arguments": action.arguments,
            "confirmed_gate_ids": action.confirmed_gate_ids,
        }
    )


def _deterministic_run_id(
    scenario_id: str,
    scenario_version: str,
    seed: int,
    initial_state: Mapping[str, Any],
    actions: tuple[Action, ...],
) -> str:
    digest = sha256(
        _canonical_json(
            {
                "scenario_id": scenario_id,
                "scenario_version": scenario_version,
                "seed": seed,
                "initial_state": initial_state,
                "actions": [
                    {
                        "environment": action.environment,
                        "operation": action.operation,
                        "arguments": action.arguments,
                        "confirmed_gate_ids": action.confirmed_gate_ids,
                    }
                    for action in actions
                ],
            }
        ).encode("utf-8")
    ).hexdigest()
    return f"run-{digest[:20]}"


def _state_digest(state: Mapping[str, Any]) -> str:
    return f"sha256:{sha256(_canonical_json(state).encode('utf-8')).hexdigest()}"


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _applies(rule: FailureRule, action: Action) -> bool:
    resources = resources_for_action(action.environment, action.operation, action.arguments)
    return rule.matches(action.environment, action.operation, resources)
