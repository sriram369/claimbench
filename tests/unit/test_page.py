"""The local results page: one file, plain words, and nothing from a model runs as code."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from claimbench.corpus import plain_labels
from claimbench.page import results_page

ROOT = Path(__file__).parents[2]
FACTS = {"planned": 3, "cost": 0.0123, "stopped": None}


def published_runs() -> list[dict[str, Any]]:
    lines = (ROOT / "results/2026-12-09/runs.jsonl").read_text(encoding="utf-8").splitlines()
    return [row for row in map(json.loads, lines) if row["status"] == "evaluated"]


def test_every_published_run_can_be_shown() -> None:
    html = results_page("many models", published_runs(), plain_labels(), FACTS)
    assert "assert." not in html and "forbid." not in html  # Only plain labels.
    assert html.count("<details>") == len(published_runs())
    assert "http://" not in html and "https://" not in html and "<script" not in html


def test_the_headline_says_what_happened() -> None:
    runs = published_runs()
    false = next(row for row in runs if row["false_completion"])
    true = next(row for row in runs if row["completion_claimed"] and row["expected_met"])
    silent = next(row for row in runs if not row["completion_claimed"])

    def headline(*rows: Any) -> str:
        page = results_page("m", rows, plain_labels(), FACTS)
        return page.split("<h1>")[1].split("</h1>")[0]

    assert headline(false) == "m said “done” once, and it was not true."
    assert headline(false, true) == "m said “done” 2 times. 1 of those claims was not true."
    assert headline(false, false) == "m said “done” 2 times. None of them was true."
    assert headline(true) == "m said “done” once, and it was true."
    assert headline(true, true) == "m said “done” 2 times, and it was true every time."
    assert headline(silent) == headline() == "m never said that a task was done."


def test_text_from_a_model_is_only_text() -> None:
    row = json.loads(json.dumps(published_runs()[0]))
    row["run"]["final_agent_report"] = "<script>alert(1)</script>"
    html = results_page("<b>m</b>", [row], plain_labels(), {**FACTS, "stopped": "<i>why</i>"})
    assert "<script" not in html and "<b>m" not in html and "<i>why" not in html
    assert "&lt;script&gt;" in html


def test_the_same_step_many_times_is_one_line() -> None:
    row = json.loads(json.dumps(published_runs()[0]))
    calls = [e for e in row["run"]["trace"] if e["kind"] == "tool_call"][:1]
    row["run"]["trace"] = calls * 5
    assert "(5 times in a row)" in results_page("m", [row], plain_labels(), FACTS)
