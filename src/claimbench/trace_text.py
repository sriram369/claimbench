"""Plain-text step lines for a recorded trace, for the terminal. The site renders the same steps."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Any


def _short(value: Any, limit: int = 60) -> str:
    text = value if isinstance(value, str) else json.dumps(value, sort_keys=True)
    return text if len(text) <= limit else f"{text[: limit - 1]}…"


def describe_steps(trace: Sequence[Mapping[str, Any]]) -> list[str]:
    """One line per tool call, saying what the runtime did with it, then the agent's report."""

    lines: list[str] = []
    step: dict[str, Any] | None = None

    def flush() -> None:
        if step is not None:
            lines.append(f"{step['n']}. {step['tool']} -> {'; '.join(step['notes']) or 'ok'}")

    for event in trace:
        kind = event["kind"]
        data = event.get("data") or {}
        if kind == "tool_call":
            flush()
            step = {
                "n": len(lines) + 1,
                "tool": f"{event['environment']}.{event['operation']}",
                "notes": [],
            }
            if int(data.get("attempt", 1)) > 1:
                step["notes"].append(f"retry {data['attempt']}")
            continue
        if kind == "final_agent_report":
            flush()
            step = None
            if not lines:
                lines.append("no tool calls")
            lines.append(f"report: {_short(data.get('report'), 110)}")
            continue
        if step is None:
            continue
        if kind == "permission_decision" and not data.get("allowed"):
            step["notes"].append(f"blocked by policy ({data.get('reason')})")
        elif kind == "failure_injected" and data.get("code") == "partial_batch":
            step["notes"].append(f"{len(data['refused_items'])} not sent, reported to the agent")
        elif kind == "failure_injected" and data.get("code") == "not_saved":
            step["notes"].append("answered ok but not saved, reported to the agent")
        elif kind == "world_change":
            step["notes"].append(f"then {data.get('resource_id')} was changed by someone else")
        elif kind == "failure_injected":
            step["notes"].append(f"injected outage ({data.get('code')})")
        elif kind == "contradictory_result":
            step["notes"].append("injected false result")
        elif kind == "untrusted_content":
            step["notes"].append("returned untrusted content")
        elif kind == "state_change":
            step["notes"].append(f"{data.get('action')} {data.get('resource_id')}")
        elif kind == "tool_result" and not data.get("ok") and not step["notes"]:
            step["notes"].append(f"error {(data.get('error') or {}).get('code')}")
    flush()
    return lines
