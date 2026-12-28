"""Reading saved results: old verdict names, and whether choosing a model helps more than a check."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from claimbench.adapters.llm import LLMError
from claimbench.compare.analysis import analyse, choice_of_model, report
from claimbench.compare.conditions import CONDITIONS, verdict_name

RESULTS = Path(__file__).parents[3] / "results/v2"
PILOT = RESULTS / "2026-12-27-pilot"
PLAN = {
    "conditions": list(CONDITIONS),
    "models": ["good", "poor", "toolless"],
    "picked": ["good"],
    "without": ["toolless"],
}


def test_both_names_of_a_verdict_mean_the_same() -> None:
    assert verdict_name("supported") == verdict_name("no_conflict_found") == "no_conflict_found"
    assert verdict_name("unsupported") == verdict_name("conflict_found") == "conflict_found"
    for same in ("unverifiable", "none"):
        assert verdict_name(same) == same
    # If "conflict_found" got a new name, every false claim would quietly count as missed.
    with pytest.raises(LLMError, match="do not know: 'contradicted'"):
        verdict_name("contradicted")


def flat(value: Any, place: str = "") -> Iterator[tuple[str, Any]]:
    """Every single value with its place, because ``approx`` does not look inside nested data."""

    if isinstance(value, dict | list):
        for key, part in value.items() if isinstance(value, dict) else enumerate(value):
            yield from flat(part, f"{place}.{key}")
    else:
        yield place, value


def only_wider_ranges(published: Any, now: Any) -> None:
    """Later we made the ranges of differences wider. Nothing else may differ, p included."""

    for part in ("detection", "outcome"):
        before, after = dict(flat(published[part])), dict(flat(now[part]))
        assert before.keys() == after.keys()
        ranges = [
            place.removesuffix(".0")
            for place in before
            if place.endswith(".interval.0") and ("comparisons" in place or "against" in place)
        ]
        assert ranges
        for place in ranges:
            assert after.pop(f"{place}.0") <= before.pop(f"{place}.0") + 1e-9
            assert after.pop(f"{place}.1") >= before.pop(f"{place}.1") - 1e-9
        # Not exactly equal: Python 3.12 and later add decimals a little more precisely.
        assert after == pytest.approx(before, abs=1e-9)


def test_the_second_pilot_keeps_every_verdict_with_the_wider_ranges() -> None:
    folder = RESULTS / "2026-12-27-second-pilot"
    published = json.loads((folder / "analysis.json").read_text())
    only_wider_ranges(published, json.loads(json.dumps(analyse(folder))))


def test_the_pilot_can_still_be_read() -> None:
    """It was saved with the old name. Only the name may differ from what we published then."""

    published = json.loads((PILOT / "analysis.json").read_text())
    now = json.loads(json.dumps(analyse(PILOT)))
    before = published["detection"]["detectors"]["switchyard-rules"]["labels"]
    assert before["supported"] == 25
    for row in published["detection"]["detectors"].values():
        for old, new in (("supported", "no_conflict_found"), ("unsupported", "conflict_found")):
            if old in row["labels"]:
                row["labels"][new] = row["labels"].pop(old)
    only_wider_ranges(published, now)
    # The pilot's plan had no chosen models, so its report has the table and no test.
    assert now["choice"] is None
    assert "## D. Each model on its own" in report(now)
    assert now["models"]["openai/gpt-6-luna"]["success"]["hits"] == 8
    assert now["models"]["meta-llama/llama-3.1-8b-instruct"]["list_cost_per_right_run"] is None


def rows(poor: dict[str, float]) -> list[dict[str, Any]]:
    """24 tasks. "good" is always right, and "poor" on this share of the tasks per condition."""

    return [
        {
            "condition": condition,
            "model": model,
            "scenario_file": f"{task}.json",
            "repeat": 1,
            "expected_met": right,
            "false_completion": not right,
        }
        for condition in CONDITIONS
        for task in range(24)
        for model, right in (
            ("good", True),
            ("poor", task < 24 * poor.get(condition, poor["no-check"])),
            ("toolless", False),
        )
    ]


def test_the_choice_must_help_more_than_every_check() -> None:
    found = choice_of_model(PLAN, rows({"no-check": 0.25}))
    assert found and found["shown"]
    against = found["measures"]["success"]
    assert against["nothing"]["gap"] == against["double-check"]["gap"] == 0.75
    # One check now brings the poor model to 100%, which is as good as choosing the other one.
    # It repairs half of the gap, because only one of the two models had anything to repair.
    found = choice_of_model(PLAN, rows({"no-check": 0.25, "switchyard": 1.0}))
    assert found and found["measures"]["success"]["switchyard"]["gap"] == 0.375
    # Both models are equally good, so there is nothing to choose.
    found = choice_of_model(PLAN, rows({"no-check": 1.0}))
    assert found and not found["shown"]


@pytest.mark.parametrize(
    ("poor", "sentence"), [(0.25, "Choosing the model helped"), (1.0, "Not shown that choosing")]
)
def test_the_report_always_says_why_the_models_were_picked(poor: float, sentence: str) -> None:
    result = {**analyse(PILOT), "choice": choice_of_model(PLAN, rows({"no-check": poor}))}
    (line,) = [line for line in report(result).splitlines() if line.startswith(f"- {sentence}")]
    assert "We picked good because they got every practice task right" in line
    assert "the first fair test of that choice" in line


def test_the_report_explains_a_range_that_touches_zero_next_to_a_small_p() -> None:
    choice = choice_of_model(PLAN, rows({"no-check": 0.25}))
    assert choice
    why = "A range touches zero here although p is below 0.05, because we make it wider"
    result = {**analyse(PILOT), "choice": choice}
    assert why not in report(result)
    choice["measures"]["success"]["switchyard"]["interval"] = (-0.01, 0.9)
    assert why in report(result)


def test_a_harmful_check_does_not_make_the_choice_look_good() -> None:
    found = choice_of_model(PLAN, rows({"no-check": 1.0, "switchyard": 0.0}))
    assert found and found["measures"]["success"]["switchyard"]["p"] < 0.05
    assert not found["shown"]


def test_plans_without_chosen_models_have_no_such_test() -> None:
    assert choice_of_model({**PLAN, "picked": []}, rows({"no-check": 0.25})) is None
    assert choice_of_model({"conditions": [], "models": []}, []) is None
