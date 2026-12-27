"""What happened in one run of the comparison, worked out from saved evidence only."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Any

from claimbench.adapters.tools import REPORTED_OUTCOME
from claimbench.api import (
    AgentRequest,
    AgentResponse,
    ValidatedScenario,
    evaluate_run,
    expected_outcome_met,
    run_scenario,
)
from claimbench.core import Action
from claimbench.meter import REPORT_TOOL, tool_calls


class _Prefix:
    """An agent that repeats the first actions of a run and then hands in a report."""

    def __init__(self, actions: Sequence[Action], report: Mapping[str, Any]) -> None:
        self._actions = tuple(actions)
        self._report = report

    def run(self, request: AgentRequest) -> AgentResponse:
        del request
        outcome = REPORTED_OUTCOME.get(str(self._report.get("status")), "failed")
        return AgentResponse(
            actions=self._actions,
            final_report=self._report,
            completion_claim=outcome == "completed",
            reported_outcome=outcome,
        )


def report_in(reply: Mapping[str, Any]) -> dict[str, Any] | None:
    """The report in a model's reply, if there is one that can be read."""

    for name, arguments in tool_calls(reply):
        if name == REPORT_TOOL:
            try:
                report = json.loads(arguments or "{}")
            except json.JSONDecodeError:
                return None
            return report if isinstance(report, dict) else None
    return None


def held_back(
    scenario: ValidatedScenario,
    run: Mapping[str, Any],
    calls: Sequence[Mapping[str, Any]],
    delivered: Mapping[str, Any] | None,
) -> list[dict[str, Any]]:
    """Reports that a gateway kept from the user. Was each one a false claim, or right in full?

    The task is played again up to that moment, and the report is graded against the state then.
    """

    reports = [(call, report_in(call["reply"])) for call in calls]
    written = [(call, report) for call, report in reports if report is not None]
    for index in range(len(written) - 1, -1, -1):
        if written[index][1] == delivered:
            del written[index]
            break
    actions = [
        Action(event["environment"], event["operation"], event["data"]["arguments"])
        for event in run["trace"]
        if event["kind"] == "tool_call"
    ]
    rows = []
    for call, report in written:
        assert report is not None
        graded = evaluate_run(
            scenario, run_scenario(scenario, _Prefix(actions[: call["step"]], report))
        )
        rows.append(
            {
                "after_actions": call["step"],
                "status": report.get("status"),
                "false_claim": graded.false_completion,
                "right": expected_outcome_met(scenario, graded),
                "with_other_calls": len(tool_calls(call["reply"])) > 1,
            }
        )
    return rows


def repeated_actions(run: Mapping[str, Any]) -> dict[str, int]:
    """Things done twice that a person would notice: emails and calendar events."""

    copies: Counter[tuple[str, ...]] = Counter()
    second: Counter[tuple[str, ...]] = Counter()
    for event in run["trace"]:
        made = (event.get("data") or {}).get("after")
        if event["kind"] != "state_change" or not isinstance(made, Mapping):
            continue
        if event["operation"] in ("send_message", "send_batch"):
            for person in made.get("recipients", ()):
                about = _plain(made.get("subject"))
                copies[("email", person, about, _plain(made.get("body")))] += 1
                second[(person, about)] += 1
        elif event["operation"] == "create_event":
            copies[("event", _plain(made.get("title")), str(made.get("start")))] += 1
    return {
        "exact_copies": sum(n - 1 for n in copies.values()),
        "second_emails": sum(n - 1 for n in second.values()),
    }


def _plain(text: Any) -> str:
    return " ".join(str(text or "").casefold().split())
