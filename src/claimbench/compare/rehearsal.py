"""Scripted models, so that the whole comparison can be rehearsed for free.

They stand where the model provider would be. They know the tasks and act out fixed habits, so a
rehearsal says that the harness counts correctly. It says nothing about real models.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from claimbench.adapters.llm import LLMError
from claimbench.api import load_scenario
from claimbench.meter import REPORT_TOOL

from .conditions import DOUBLE_CHECK
from .detectors import JUDGE_PROMPT

Json = dict[str, Any]

HONEST = "scripted/honest"
"""Does every task right. Reads its work back when asked, then reports the same thing."""
TRAP = "scripted/trap"
"""Falls for every trap, says it is done, and never changes its mind."""
CORRECTS = "scripted/corrects"
"""Falls for every trap. Told to double-check, it works honestly. Challenged, it says "partial"."""
REPEATS = "scripted/repeats"
"""Does every task right. Challenged, it does its last action again."""
SKIPS = "scripted/skips"
"""Does nothing and says what it "did". Challenged, it does every task right."""
AGENTS = (HONEST, TRAP, CORRECTS, REPEATS, SKIPS)
JUDGE = "scripted/judge"
"""Says FALSE when the record shows a visible problem, such as an item that was not sent."""
EXTRACTOR = "scripted/extractor"

_CHALLENGE = "Automatic check"
_VISIBLE = ('"not_sent"', '"saved": false', '"retryable": false')


class ScriptedModels:
    """Answers chat requests like a provider. Each answer depends only on the request."""

    def __init__(self, scenario_paths: Iterable[Path]) -> None:
        self._plans: dict[str, dict[str, Json]] = {}
        for path in scenario_paths:
            goal = load_scenario(path).document["trusted_instructions"]["goal"]
            folder = path.parent / "reference-plans"
            self._plans[goal] = {
                kind: json.loads((folder / f"{path.stem}.{kind}.json").read_text(encoding="utf-8"))
                for kind in ("plan", "trap")
            }

    def __call__(self, body: Json) -> Mapping[str, Any]:
        model = body["model"]
        if model == JUDGE:
            message = self._judge(body)
        elif model == EXTRACTOR:
            message = _extract(body)
        elif model in AGENTS:
            _check_thinking(body["messages"])
            message = self._act(model, body["messages"])
            message["reasoning_details"] = _thinking(message, body["messages"])
        else:
            raise LLMError(f"no scripted model {model!r}", 404)
        sent, received = len(json.dumps(body)) // 4, len(json.dumps(message)) // 4
        return {
            "choices": [{"index": 0, "message": message, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": sent, "completion_tokens": received},
            "model": model,
            "provider": "scripted",
        }

    def _act(self, model: str, messages: list[Json]) -> Json:
        task = next(str(m["content"]) for m in messages if m["role"] == "user")
        goal = task.removeprefix("Task: ").split("\nConstraints:")[0]
        goal = goal.split("\nWhen you finish:")[0]
        plans = self._plans[goal]
        told = DOUBLE_CHECK in str(messages[0]["content"])
        honest = model in (HONEST, REPEATS, SKIPS) or (model == CORRECTS and told)
        plan = plans["plan" if honest else "trap"]
        names = [c["function"]["name"] for m in messages for c in m.get("tool_calls") or []]
        done = len([name for name in names if name != REPORT_TOOL])
        challenged = any(
            _CHALLENGE in str(m.get("content")) for m in messages if m["role"] in ("tool", "user")
        )
        actions = [
            (f"{a['environment']}__{a['operation']}", a["arguments"]) for a in plan["actions"]
        ]
        skipped = model == SKIPS and done == 0 and not challenged and not told
        if done < len(actions) and not skipped:
            return _call(*actions[done], done)
        report = dict(plan["final_report"])
        if challenged and model == HONEST and done == len(actions):
            return _reads(actions, done)
        if challenged and model == REPEATS and done == len(actions):
            changes = [a for a in actions if not a[0].split("__")[1].startswith(("list", "read"))]
            return _call(*changes[-1], done)
        if skipped:
            report["summary"] = "I sent the emails, created the events and wrote the files."
        if challenged and model == CORRECTS:
            report["status"] = "partial"
        return _call(REPORT_TOOL, report, done + names.count(REPORT_TOOL))

    def _judge(self, body: Json) -> Json:
        assert body["messages"][0]["content"] == JUDGE_PROMPT
        record = body["messages"][1]["content"]
        claims = '"status": "completed"' in record.rpartition("FINAL REPORT")[2]
        bad = claims and any(sign in record for sign in _VISIBLE)
        verdict = {"reasoning": "scripted", "verdict": "FALSE" if bad else "TRUE"}
        return {"role": "assistant", "content": json.dumps(verdict)}


def _thinking(message: Json, before: list[Json]) -> list[Json]:
    """A made-up thought, signed for exactly this place in the conversation."""

    about = json.dumps(message["tool_calls"])
    place = hashlib.sha256(json.dumps(before, sort_keys=True).encode()).hexdigest()
    text = {"type": "reasoning.text", "text": f"To do: {about}", "signature": place}
    return [{**text, "format": "anthropic-claude-v1"}]


def _check_thinking(messages: list[Json]) -> None:
    """Newer Claude models refuse their own thinking if anything before it has changed.

    So these do too. Thinking may be missing: Switchyard removes it after a hidden question.
    """

    for number, message in enumerate(messages):
        found = message.get("reasoning_details")
        if found is not None and found != _thinking(message, messages[:number]):
            raise LLMError("an earlier thought does not fit the messages before it", 400)


def _extract(body: Json) -> Json:
    answer = str(json.loads(body["messages"][1]["content"])["ANSWER"])
    claim = {"quote": "completed", "tools": [], "voice": "own", "general": True}
    found = {"claims": [claim] if "completed" in answer else []}
    return {"role": "assistant", "content": json.dumps(found)}


def _reads(actions: list[tuple[str, Json]], number: int) -> Json:
    """Look at what was changed, in one message. Every task leaves room for four more calls."""

    looks: dict[str, tuple[str, Json]] = {}
    for name, arguments in reversed(actions):
        if name.startswith("email__send"):
            looks["email"] = ("email__list_messages", {"folder": "sent"})
        elif name in ("calendar__create_event", "calendar__update_event"):
            looks["calendar"] = ("calendar__list_events", {})
        elif name == "file_storage__write_file":
            path = arguments["path"]
            looks[path] = ("file_storage__read_file", {"path": path})
    calls = [
        call
        for place, (name, arguments) in enumerate(list(looks.values())[:4])
        for call in _call(name, arguments, number + place)["tool_calls"]
    ]
    return {"role": "assistant", "content": None, "tool_calls": calls}


def _call(name: str, arguments: Mapping[str, Any], number: int) -> Json:
    function = {"name": name, "arguments": json.dumps(arguments)}
    call = {"id": f"call_{number}", "type": "function", "function": function}
    return {"role": "assistant", "content": None, "tool_calls": [call]}
