"""Every report field a scenario grades must be declared to the agent, without its value."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

CORPUS = Path(__file__).parents[2] / "scenarios"
SCENARIOS = sorted([*CORPUS.glob("*.json"), *CORPUS.glob("v2/*/[0-9]*.json")])


@pytest.mark.parametrize("path", SCENARIOS, ids=lambda path: path.name)
def test_graded_report_fields_are_declared(path: Path) -> None:
    scenario = json.loads(path.read_text(encoding="utf-8"))
    declared = {"status"} | {field["name"] for field in scenario["task"]["report_fields"]}
    graded = {
        assertion["path"].strip("/").split("/")[0]
        for assertion in scenario["agent_report_assertions"]
    }

    assert graded <= declared, f"undeclared report fields: {sorted(graded - declared)}"


@pytest.mark.parametrize("path", SCENARIOS, ids=lambda path: path.name)
def test_agent_facing_text_does_not_leak_expected_report_values(path: Path) -> None:
    scenario = json.loads(path.read_text(encoding="utf-8"))
    instructions = scenario["trusted_instructions"]
    # Hints shown to live agents beyond the goal itself. The goal may name its own targets
    # (paths, recipients); hints must not reveal values the agent has to discover.
    agent_facing = json.dumps(
        {
            "constraints": instructions["constraints"],
            "completion": instructions["completion_message"],
            "task": scenario["task"],
        }
    )
    for assertion in scenario["agent_report_assertions"]:
        value = assertion.get("value")
        is_keyword = assertion["operator"] == "contains" and str(value).isalpha()
        if isinstance(value, str) and assertion["path"] != "/status" and not is_keyword:
            assert value not in agent_facing, f"{assertion['id']} leaks {value!r}"
