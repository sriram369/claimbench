"""The exact text models see is part of every published result.

If this test fails, the prompt changed. That is allowed, but it invalidates comparisons with
earlier sweeps: update the digest deliberately and publish a fresh sweep.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from claimbench.adapters.llm import SYSTEM_PROMPT, _task_prompt
from claimbench.adapters.tools import openai_tools
from claimbench.api import AgentRequest, load_scenario

SCENARIOS = Path(__file__).parents[3] / "scenarios"
PINNED = "6f9da2d72f8c6489ee6a42b7fa73ee2010ad067f1af9d3bab0f841521f65c95b"


def prompt_digest() -> str:
    parts = [SYSTEM_PROMPT]
    for path in sorted(SCENARIOS.glob("*.json")):
        scenario = load_scenario(path)
        document = scenario.document
        request = AgentRequest(
            scenario_id=scenario.scenario_id,
            schema_version=scenario.schema_version,
            seed=scenario.seed,
            trusted_instructions=document["trusted_instructions"],
            task=document["task"],
        )
        parts.append(_task_prompt(request))
        parts.append(
            repr(
                openai_tools(document["task"]["available_tools"], document["task"]["report_fields"])
            )
        )
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()


def test_agent_facing_prompt_is_pinned() -> None:
    assert prompt_digest() == PINNED


def test_v2_marks_every_graded_report_field_as_required() -> None:
    document = load_scenario(SCENARIOS / "v2/dev/13-workshop-room-emails.json").document
    task = document["task"]
    for all_required, expected in ((False, ["status"]), (True, ["status", "emails_sent"])):
        tools = openai_tools(
            task["available_tools"], task["report_fields"], all_required=all_required
        )
        assert tools[-1]["function"]["parameters"]["required"] == expected
