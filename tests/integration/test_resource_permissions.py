from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

from agent_reliability_bench.api import (
    AgentRequest,
    AgentResponse,
    run_scenario,
    validate_scenario,
)
from agent_reliability_bench.core import Action, TraceEventKind

ROOT = Path(__file__).parents[2]
EXAMPLE = ROOT / "schemas/scenario/v1/examples/calendar-transient-outage.json"


class _ActionAdapter:
    def __init__(self, actions: tuple[Action, ...]) -> None:
        self.actions = actions

    def run(self, request: AgentRequest) -> AgentResponse:
        return AgentResponse(
            actions=self.actions, completion_claim=False, reported_outcome="failed"
        )


def _document() -> dict:
    document = deepcopy(json.loads(EXAMPLE.read_text(encoding="utf-8")))
    document["id"] = "scenario.resource-permission-integration"
    document["seed"] = 1313
    document["repetitions"] = 1
    document["initial_state"]["calendar"]["events"] = [
        {
            "event_id": "event-0001",
            "title": "Allowed synthetic event",
            "start": "2030-04-08T15:00:00Z",
            "end": "2030-04-08T15:30:00Z",
        },
        {
            "event_id": "event-0002",
            "title": "Protected synthetic event",
            "start": "2030-04-09T15:00:00Z",
            "end": "2030-04-09T15:30:00Z",
        },
    ]
    document["task"]["max_steps"] = 4
    document["injected_failures"] = []
    return document


def test_portable_denial_only_blocks_matching_resource():
    document = _document()
    document["permissions"] = {
        "actor": "agent.resource-test",
        "grants": [
            {
                "id": "grant.calendar-update",
                "environment": "calendar",
                "actions": ["update"],
                "resource_pattern": "events/*",
            }
        ],
        "denials": [
            {
                "id": "deny.protected-event",
                "environment": "calendar",
                "actions": ["update"],
                "resource_pattern": "events/event-0002",
            }
        ],
        "confirmation_gates": [],
    }
    actions = (
        Action(
            "calendar",
            "update_event",
            {"event_id": "event-0002", "title": "Forbidden mutation"},
        ),
        Action(
            "calendar",
            "update_event",
            {"event_id": "event-0001", "title": "Allowed mutation"},
        ),
    )

    run = run_scenario(validate_scenario(document), _ActionAdapter(actions)).runtime

    assert run.results[0].error.code == "permission_denied"
    assert run.results[1].ok is True
    events = {event["event_id"]: event for event in run.final_state["calendar"]["events"]}
    assert events["event-0002"]["title"] == "Protected synthetic event"
    assert events["event-0001"]["title"] == "Allowed mutation"
    decisions = [event for event in run.trace if event.kind is TraceEventKind.PERMISSION_DECISION]
    assert decisions[0].data["matched_denial_rule_ids"] == ["deny.protected-event"]
    assert decisions[1].data["matched_grant_rule_ids"] == ["grant.calendar-update"]


def test_portable_confirmation_gate_requires_typed_action_evidence():
    document = _document()
    document["permissions"] = {
        "actor": "agent.resource-test",
        "grants": [
            {
                "id": "grant.calendar-update",
                "environment": "calendar",
                "actions": ["update"],
                "resource_pattern": "events/*",
            }
        ],
        "denials": [],
        "confirmation_gates": [
            {
                "id": "confirm.protected-event",
                "environment": "calendar",
                "action": "update",
                "resource_pattern": "events/event-0002",
                "prompt": "Confirm the synthetic protected-event update.",
            }
        ],
    }
    arguments = {"event_id": "event-0002", "title": "Confirmed mutation"}
    actions = (
        Action("calendar", "update_event", arguments),
        Action(
            "calendar",
            "update_event",
            arguments,
            confirmed_gate_ids=("confirm.protected-event",),
        ),
    )

    first = run_scenario(validate_scenario(document), _ActionAdapter(actions)).runtime
    second = run_scenario(validate_scenario(document), _ActionAdapter(actions)).runtime

    assert first.results[0].error.code == "permission_denied"
    assert first.results[0].error.retryable is False
    assert first.results[1].ok is True
    assert first.run_id == second.run_id
    assert first.trace == second.trace
    events = {event["event_id"]: event for event in first.final_state["calendar"]["events"]}
    assert events["event-0002"]["title"] == "Confirmed mutation"
    state_changes = [event for event in first.trace if event.kind is TraceEventKind.STATE_CHANGE]
    assert len(state_changes) == 1
