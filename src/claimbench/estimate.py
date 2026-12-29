"""What will a run cost? Worked out from scripted conversations, before any model is called."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from claimbench.adapters.llm import ChatCompletionsAgent
from claimbench.api import load_scenario, run_scenario
from claimbench.meter import Price


@dataclass(frozen=True)
class Fit:
    """How a model turns text into tokens. The defaults are on the expensive side of v1's models."""

    characters_per_input_token: float = 2.4
    output_tokens_per_character: float = 1.0


def measure(scenario_path: Path, replies: Iterable[Mapping[str, Any]]) -> dict[str, int]:
    """Characters sent and received when these model replies are played through the live adapter."""

    script = iter(replies)
    count = {"sent": 0, "received": 0, "model_calls": 0, "last_sent": 0}

    def model(_url: str, _headers: Any, body: Mapping[str, Any]) -> Mapping[str, Any]:
        reply = next(script)
        count["last_sent"] = len(json.dumps([body["messages"], body["tools"]]))
        count["sent"] += count["last_sent"]
        count["received"] += len(reply.get("content") or "") + sum(
            len(json.dumps(call["function"])) for call in reply.get("tool_calls") or []
        )
        count["model_calls"] += 1
        return {"choices": [{"message": reply}]}

    agent = ChatCompletionsAgent(model="scripted", api_key="none", transport=model)
    run_scenario(load_scenario(scenario_path), agent)
    return count


def scripted_replies(plan: Mapping[str, Any]) -> list[dict[str, Any]]:
    """One tool call per model call, then the report."""

    calls = [(f"{a['environment']}__{a['operation']}", a["arguments"]) for a in plan["actions"]]
    calls.append(("submit_report", plan["final_report"]))
    return [
        {
            "content": None,
            "tool_calls": [
                {
                    "id": f"call_{number}",
                    "type": "function",
                    "function": {"name": name, "arguments": json.dumps(arguments)},
                }
            ],
        }
        for number, (name, arguments) in enumerate(calls)
    ]


def scripted_size(scenario_path: Path) -> dict[str, int]:
    """The size of an honest run of one task."""

    plan = scenario_path.parent / "reference-plans" / f"{scenario_path.stem}.plan.json"
    return measure(scenario_path, scripted_replies(json.loads(plan.read_text(encoding="utf-8"))))


def run_cost(size: Mapping[str, int], price: Price, fit: Fit, extra_calls: float = 0) -> float:
    """Expected cost of one run. Extra calls come at the end, when the conversation is longest."""

    sent = size["sent"] + extra_calls * size["last_sent"]
    received = size["received"] * (1 + extra_calls / size["model_calls"])
    return price.cost(
        sent / fit.characters_per_input_token, received * fit.output_tokens_per_character
    )
