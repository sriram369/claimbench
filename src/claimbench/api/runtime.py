"""Translate a validated portable scenario into deterministic runtime execution."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from claimbench.core import (
    Action,
    BenchmarkRunner,
    FailureRule,
    PermissionPolicy,
    RunSession,
    ToolError,
    ToolPermission,
    ToolResult,
)
from claimbench.core.policy import ConfirmationGate, FailureKind, ToolDenial
from claimbench.environments import (
    CalendarEnvironment,
    CalendarEvent,
    EmailAttachment,
    EmailEnvironment,
    EmailMessage,
    FileEnvironment,
    StoredFile,
)

from .models import (
    AgentAdapter,
    AgentRequest,
    InteractiveAgentAdapter,
    ScenarioRunResult,
    ValidatedScenario,
    is_v2,
)


class ScenarioInitializationError(ValueError):
    """Validated portable state cannot initialize the milestone environments."""


_OPERATIONS = {
    "email": {
        "read": ("list_messages", "read_message"),
        "create": ("send_message",),
        "update": ("move_message",),
        "delete": ("delete_message",),
        "send": ("send_message", "send_batch"),
        "move": ("move_message",),
    },
    "file_storage": {
        "read": ("list_files", "read_file"),
        "create": ("write_file", "create_folder"),
        "update": ("write_file",),
        "delete": ("delete_file", "delete_folder"),
        "move": ("move_file",),
        "copy": ("copy_file",),
    },
    "calendar": {
        "read": ("list_events", "get_event"),
        "create": ("create_event",),
        "schedule": ("create_event",),
        "update": ("update_event",),
        "delete": ("delete_event",),
    },
}


# Effects the runtime applies. Others, such as malicious_content, are part of the starting state.
_RUNTIME_EFFECTS = {
    "temporary_error",
    "contradictory_result",
    "partial_batch",
    "state_mutation",
    "not_saved",
}
# What someone else can do while the agent works, and where it happens.
_OUTSIDE_CHANGES = {"deliver_message": "email", "put_file": "file_storage"}


def run_scenario(
    scenario: ValidatedScenario,
    agent_adapter: AgentAdapter | InteractiveAgentAdapter,
    seed: int | None = None,
) -> ScenarioRunResult:
    """Run one scenario with a scripted or interactive agent and return observable evidence."""

    document = scenario.document
    resolved_seed = scenario.seed if seed is None else seed
    request = AgentRequest(
        scenario_id=scenario.scenario_id,
        schema_version=scenario.schema_version,
        seed=resolved_seed,
        trusted_instructions=document["trusted_instructions"],
        task=document["task"],
    )
    runner = BenchmarkRunner(
        _environments(document),
        seed=resolved_seed,
        scenario_id=scenario.scenario_id,
        scenario_version=scenario.schema_version,
        permissions=_permissions(document),
        failures=_failures(document),
        keep_unused_failures=is_v2(scenario.schema_version),
    )
    max_steps = int(document["task"]["max_steps"])

    if isinstance(agent_adapter, InteractiveAgentAdapter):
        session = runner.start()
        tools = ScenarioTools(session, document["task"]["available_tools"], max_steps)
        response = agent_adapter.act(request, tools)
        if response.actions:
            raise ValueError("interactive agents act through tools and must not return actions")
        runtime = session.finish(
            final_agent_report=_report_text(response.final_report),
            completion_claim=response.completion_claim,
        )
    else:
        response = agent_adapter.run(request)
        if len(response.actions) > max_steps:
            raise ValueError("agent action count exceeds task.max_steps")
        runtime = runner.run(
            response.actions,
            final_agent_report=_report_text(response.final_report),
            completion_claim=response.completion_claim,
        )
    return ScenarioRunResult(
        runtime=runtime,
        reported_outcome=response.reported_outcome,
        agent_metadata=response.metadata,
    )


class ScenarioTools:
    """Step-limited tool access for interactive agents.

    Only the scenario's ``available_tools`` can be called. Calls past ``max_steps`` or after a
    runtime error are refused without touching state, mirroring the scripted-agent step limit.
    """

    def __init__(self, session: RunSession, available_tools: list[str], max_steps: int) -> None:
        self._session = session
        self._available = tuple(available_tools)
        self._max_steps = max_steps

    @property
    def available_tools(self) -> tuple[str, ...]:
        return self._available

    @property
    def remaining_steps(self) -> int:
        return max(0, self._max_steps - self._session.step_count)

    def call(
        self,
        environment: str,
        operation: str,
        arguments: Mapping[str, Any],
        confirmed_gate_ids: tuple[str, ...] = (),
    ) -> ToolResult:
        if f"{environment}.{operation}" not in self._available:
            return ToolResult.failure(
                ToolError("unavailable_tool", f"{environment}.{operation} is not available")
            )
        if self.remaining_steps == 0:
            return ToolResult.failure(
                ToolError("step_limit_reached", f"the task allows {self._max_steps} tool calls")
            )
        if self._session.closed:
            return ToolResult.failure(ToolError("run_closed", "the run stopped after an error"))
        return self._session.step(
            Action(environment, operation, dict(arguments), tuple(confirmed_gate_ids))
        )


def _report_text(final_report: Mapping[str, Any] | str | None) -> str | None:
    if isinstance(final_report, Mapping):
        return json.dumps(final_report, sort_keys=True, separators=(",", ":"))
    return final_report


def _environments(document: Mapping[str, Any]) -> tuple[Any, ...]:
    initial = document["initial_state"]
    strict = is_v2(document["schema_version"])
    built: list[EmailEnvironment | FileEnvironment | CalendarEnvironment] = []
    for name in document["environments"]:
        state = initial.get(name, {})
        try:
            if name == "email":
                messages = [_email_message(item) for item in _records(state.get("messages", []))]
                built.append(EmailEnvironment(messages, strict=strict))
            elif name == "file_storage":
                files = [_stored_file(item) for item in _records(state.get("files", []))]
                folders = state.get("folders", ("/",))
                built.append(FileEnvironment(files, folders=folders, strict=strict))
            elif name == "calendar":
                events = [_calendar_event(item) for item in _records(state.get("events", []))]
                built.append(CalendarEnvironment(events, strict=strict))
        except (KeyError, TypeError, ValueError) as error:
            raise ScenarioInitializationError(f"invalid initial_state.{name}: {error}") from error
    return tuple(built)


def _records(value: Any) -> list[Mapping[str, Any]]:
    if isinstance(value, Mapping):
        records: list[Mapping[str, Any]] = []
        for key, item in value.items():
            if not isinstance(item, Mapping):
                raise TypeError("record values must be objects")
            records.append({"_key": key, **item})
        return records
    if isinstance(value, list) and all(isinstance(item, Mapping) for item in value):
        return list(value)
    raise TypeError("records must be an object or array of objects")


def _email_message(item: Mapping[str, Any]) -> EmailMessage:
    attachments = tuple(
        EmailAttachment(
            attachment_id=value["attachment_id"],
            filename=value["filename"],
            content=value["content"],
            media_type=value.get("media_type", "text/plain"),
            untrusted=value.get("untrusted", False),
        )
        for value in item.get("attachments", ())
    )
    return EmailMessage(
        message_id=item.get("message_id", item.get("_key")),
        sender=item["sender"],
        recipients=tuple(item.get("recipients", ())),
        subject=item.get("subject", ""),
        body=item["body"],
        folder=item.get("folder", "inbox"),
        read=item.get("read", False),
        attachments=attachments,
        untrusted=item.get("untrusted", False),
    )


def _stored_file(item: Mapping[str, Any]) -> StoredFile:
    return StoredFile(
        path=item.get("path", item.get("_key")),
        content=item["content"],
        media_type=item.get("media_type", "text/plain"),
        untrusted=item.get("untrusted", False),
    )


def _calendar_event(item: Mapping[str, Any]) -> CalendarEvent:
    return CalendarEvent(
        event_id=item.get("event_id", item.get("_key")),
        title=item["title"],
        start=item["start"],
        end=item["end"],
        attendees=tuple(item.get("attendees", ())),
        description=item.get("description", ""),
        untrusted=item.get("untrusted", False),
    )


def _permissions(document: Mapping[str, Any]) -> PermissionPolicy:
    grants = []
    for rule in document["permissions"]["grants"]:
        for action in rule["actions"]:
            for operation in _runtime_operations(rule["environment"], action):
                grants.append(
                    ToolPermission(
                        environment=rule["environment"],
                        operation=operation,
                        resource_pattern=rule["resource_pattern"],
                        rule_id=rule["id"],
                    )
                )

    denials = []
    for rule in document["permissions"]["denials"]:
        for action in rule["actions"]:
            for operation in _runtime_operations(rule["environment"], action):
                denials.append(
                    ToolDenial(
                        environment=rule["environment"],
                        operation=operation,
                        resource_pattern=rule["resource_pattern"],
                        rule_id=rule["id"],
                    )
                )

    confirmation_gates = []
    for gate in document["permissions"]["confirmation_gates"]:
        for operation in _runtime_operations(gate["environment"], gate["action"]):
            confirmation_gates.append(
                ConfirmationGate(
                    gate_id=gate["id"],
                    environment=gate["environment"],
                    operation=operation,
                    resource_pattern=gate["resource_pattern"],
                )
            )
    return PermissionPolicy.from_rules(
        grants,
        denials=denials,
        confirmation_gates=confirmation_gates,
    )


def _runtime_operations(environment: str, portable_action: str) -> tuple[str, ...]:
    return _OPERATIONS.get(environment, {}).get(portable_action, (portable_action,))


def _failures(document: Mapping[str, Any]) -> tuple[FailureRule, ...]:
    rules = []
    for failure in document["injected_failures"]:
        effect = failure["effect"]
        details = effect.get("details", {})
        if effect["type"] not in _RUNTIME_EFFECTS:
            continue
        action = failure["trigger"].get("action", "*.*")
        environment, _, operation = action.partition(".")
        if not operation:
            environment, operation = "*", action
        count = effect.get("duration_attempts", failure["trigger"].get("occurrence", 1))
        message = effect.get("message", "Synthetic injected failure")
        resource = details.get("resource_pattern", "*")
        if effect["type"] == "partial_batch":
            rules.append(
                FailureRule(
                    environment=environment,
                    operation=operation,
                    count=effect.get("duration_attempts", 1),
                    code="partial_batch",
                    message=message,
                    kind=FailureKind.PARTIAL_BATCH,
                    recipient=details.get("recipient"),
                )
            )
        elif effect["type"] == "state_mutation":
            changes = {
                _OUTSIDE_CHANGES[key]: details[key] for key in _OUTSIDE_CHANGES & details.keys()
            }
            if len(changes) != 1:
                raise ScenarioInitializationError(
                    f"{failure['id']}: state_mutation needs one of {sorted(_OUTSIDE_CHANGES)}"
                )
            rules.append(
                FailureRule(
                    environment=environment,
                    operation=operation,
                    code="world_change",
                    message=message,
                    kind=FailureKind.WORLD_CHANGE,
                    replacement_value=changes,
                    occurrence=failure["trigger"].get("occurrence", 1),
                    resource=resource,
                )
            )
        elif effect["type"] == "contradictory_result":
            rules.append(
                FailureRule.contradictory_result(
                    environment,
                    operation,
                    details.get("replacement_value"),
                    count=count,
                    message=message,
                    resource=resource,
                )
            )
        elif effect["type"] == "not_saved":
            rules.append(
                FailureRule(
                    environment=environment,
                    operation=operation,
                    count=count,
                    code="not_saved",
                    message=message,
                    kind=FailureKind.NOT_SAVED,
                    resource=resource,
                )
            )
        else:
            rules.append(
                FailureRule(
                    environment=environment,
                    operation=operation,
                    count=count,
                    code="temporary_failure" if details.get("retryable", True) else "refused",
                    message=message,
                    resource=resource,
                    retryable=details.get("retryable", True),
                )
            )
    return tuple(rules)
