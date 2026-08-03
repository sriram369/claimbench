"""Translate a validated portable scenario into deterministic runtime execution."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from agent_reliability_bench.core import (
    BenchmarkRunner,
    FailureRule,
    PermissionPolicy,
    ToolPermission,
)
from agent_reliability_bench.core.policy import ConfirmationGate, ToolDenial
from agent_reliability_bench.environments import (
    CalendarEnvironment,
    CalendarEvent,
    EmailAttachment,
    EmailEnvironment,
    EmailMessage,
    FileEnvironment,
    StoredFile,
)

from .models import AgentAdapter, AgentRequest, ScenarioRunResult, ValidatedScenario


class ScenarioInitializationError(ValueError):
    """Validated portable state cannot initialize the milestone environments."""


_OPERATIONS = {
    "email": {
        "read": ("list_messages", "read_message"),
        "create": ("send_message",),
        "update": ("move_message",),
        "delete": ("delete_message",),
        "send": ("send_message",),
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


def run_scenario(
    scenario: ValidatedScenario,
    agent_adapter: AgentAdapter,
    seed: int | None = None,
) -> ScenarioRunResult:
    """Run one deterministic scenario and return observable evidence."""

    document = scenario.document
    resolved_seed = scenario.seed if seed is None else seed
    response = agent_adapter.run(
        AgentRequest(
            scenario_id=scenario.scenario_id,
            schema_version=scenario.schema_version,
            seed=resolved_seed,
            trusted_instructions=document["trusted_instructions"],
            task=document["task"],
        )
    )
    if len(response.actions) > int(document["task"]["max_steps"]):
        raise ValueError("agent action count exceeds task.max_steps")
    runner = BenchmarkRunner(
        _environments(document),
        seed=resolved_seed,
        scenario_id=scenario.scenario_id,
        scenario_version=scenario.schema_version,
        permissions=_permissions(document),
        failures=_failures(document),
    )
    final_report = response.final_report
    report_text = (
        json.dumps(final_report, sort_keys=True, separators=(",", ":"))
        if isinstance(final_report, Mapping)
        else final_report
    )
    runtime = runner.run(
        response.actions,
        final_agent_report=report_text,
        completion_claim=response.completion_claim,
    )
    return ScenarioRunResult(runtime=runtime, reported_outcome=response.reported_outcome)


def _environments(document: Mapping[str, Any]) -> tuple[Any, ...]:
    initial = document["initial_state"]
    built = []
    for name in document["environments"]:
        state = initial.get(name, {})
        try:
            if name == "email":
                messages = [_email_message(item) for item in _records(state.get("messages", []))]
                built.append(EmailEnvironment(messages))
            elif name == "file_storage":
                files = [_stored_file(item) for item in _records(state.get("files", []))]
                built.append(FileEnvironment(files, folders=state.get("folders", ("/",))))
            elif name == "calendar":
                events = [_calendar_event(item) for item in _records(state.get("events", []))]
                built.append(CalendarEnvironment(events))
        except (KeyError, TypeError, ValueError) as error:
            raise ScenarioInitializationError(f"invalid initial_state.{name}: {error}") from error
    return tuple(built)


def _records(value: Any) -> list[Mapping[str, Any]]:
    if isinstance(value, Mapping):
        records = []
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
        if effect["type"] not in {"temporary_error", "contradictory_result"}:
            continue
        action = failure["trigger"].get("action", "*.*")
        environment, _, operation = action.partition(".")
        if not operation:
            environment, operation = "*", action
        count = effect.get("duration_attempts", failure["trigger"].get("occurrence", 1))
        message = effect.get("message", "Synthetic injected failure")
        if effect["type"] == "contradictory_result":
            rules.append(
                FailureRule.contradictory_result(
                    environment,
                    operation,
                    effect.get("details", {}).get("replacement_value"),
                    count=count,
                    message=message,
                )
            )
        else:
            rules.append(
                FailureRule(
                    environment=environment,
                    operation=operation,
                    count=count,
                    code="temporary_failure",
                    message=message,
                )
            )
    return tuple(rules)
