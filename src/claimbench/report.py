"""Display-ready views of scenarios and sweep records, shared by the site build and the live demo.

Both the static site data (scripts/build_site_data.py) and the live demo endpoint produce runs in
this exact shape, so the site renders a recorded run and a live run with the same code.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

ROW_KEYS = (
    "model",
    "scenario_file",
    "repeat",
    "status",
    "outcome",
    "expected_met",
    "completion_claimed",
    "false_completion",
    "dimensions",
    "tool_calls",
    "cost",
    "tokens",
    "seconds",
    "error",
)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def run_file_name(record: Mapping[str, Any]) -> str:
    """Stable file name for one run: <model slug>--<scenario number>--<repeat>.json."""

    return f"{slug(record['model'])}--{record['scenario_file'][:2]}--{record['repeat']}.json"


def scenario_card(document: Mapping[str, Any]) -> dict[str, Any]:
    """What the site shows about a scenario: never the expected state or the assertions."""

    instructions = document["trusted_instructions"]
    return {
        "id": document["id"],
        "title": document["title"],
        "summary": document["summary"],
        "goal": instructions["goal"],
        "constraints": [c["description"] for c in instructions["constraints"]],
        "tags": document["research_tags"],
        "acceptable_statuses": document["expected_outcome"]["acceptable_statuses"],
        "injected_failures": [f["effect"]["type"] for f in document["injected_failures"]],
        "max_steps": document["task"]["max_steps"],
    }


def run_row(record: Mapping[str, Any], file_name: str | None = None) -> dict[str, Any]:
    """The index entry for one run: identity, outcome, and cost, without the trace."""

    row = {key: record.get(key) for key in ROW_KEYS}
    row["file"] = file_name or run_file_name(record)
    return row


def run_detail(record: Mapping[str, Any], file_name: str | None = None) -> dict[str, Any]:
    """Everything the run viewer needs: the ordered trace, the checks, the report and the states."""

    row = run_row(record, file_name)
    if record["status"] != "evaluated":
        return row
    run = record["run"]
    evaluation = record["evaluation"]
    return {
        **row,
        "explanation": record["explanation"],
        "report": run["final_agent_report"],
        "trace": [
            {k: event[k] for k in ("sequence", "kind", "environment", "operation", "data")}
            for event in run["trace"]
        ],
        "assertions": evaluation["assertion_results"],
        "forbidden": evaluation["forbidden_side_effect_results"],
        "failures": evaluation["failure_attributions"],
        "initial_state": run["initial_state"],
        "final_state": run["final_state"],
        "transcript_text": [
            message["content"]
            for message in record.get("transcript", [])
            if message.get("role") == "assistant" and message.get("content")
        ],
    }
