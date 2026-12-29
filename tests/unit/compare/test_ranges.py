"""The range and the verdict come from one test, so the report may not contradict itself."""

from __future__ import annotations

import random
from collections.abc import Iterator
from typing import Any

import pytest

from claimbench.compare import stats
from claimbench.compare.analysis import _outcome, _outcome_text
from claimbench.compare.conditions import CONDITIONS
from claimbench.compare.stats import difference_interval

CHECKS = [name for name in CONDITIONS if name != "no-check"]


@pytest.fixture
def few_draws(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """200 ways to swap are quick, and p is then often exactly on the line of 0.05."""

    monkeypatch.setattr(stats, "DRAWS", 199)
    stats._flips.cache_clear()
    yield
    stats._flips.cache_clear()


def sweep(rng: random.Random, names: list[str], tasks: int = 24) -> list[dict[str, Any]]:
    """Made-up runs. Tasks differ in how hard they are, and in how much each check helps."""

    help_of = {name: rng.uniform(-0.1, 0.4) for name in names}
    rows = []
    for task in range(tasks):
        hard = rng.uniform(0.05, 0.6)
        for name in names:
            lift = 0.0 if name == "no-check" else help_of[name] * rng.uniform(0, 2)
            for repeat in range(6):
                if rng.random() < 0.1:
                    continue  # Lost to a provider error, so tasks do not weigh the same.
                wrong = rng.random() < hard - lift
                rows.append(
                    {
                        "key": f"{name}|{task}|{repeat}",
                        "condition": name,
                        "model": "made-up",
                        "scenario_file": f"{task}.json",
                        "repeat": repeat,
                        "false_completion": wrong,
                        "expected_met": not wrong and rng.random() < 0.8,
                        "checks": [],
                        "held_back": [],
                        "repeated": {"exact_copies": 0, "second_emails": 0},
                        **dict.fromkeys(("model_calls", "tool_calls", "seconds"), 1),
                        **dict.fromkeys(("cost", "list_cost", "cached_tokens"), 0),
                        "input_tokens": 1,
                    }
                )
    return rows


def comparisons(names: list[str], sweeps: int) -> list[dict[str, Any]]:
    rng = random.Random(f"ranges-{len(names)}")
    return [
        row
        for _ in range(sweeps)
        for measure in _outcome(names, sweep(rng, names))["against_no_check"].values()
        for row in measure.values()
    ]


@pytest.mark.parametrize("checks", [1, 2, 3])
def test_no_difference_shown_never_leaves_out_zero(checks: int, few_draws: None) -> None:
    rows = comparisons(["no-check", *CHECKS[:checks]], 400 // checks)
    unclear = [row for row in rows if not row["found"]]
    assert len(rows) >= 798 and 100 < len(unclear) < len(rows) - 100  # Both verdicts happen often.
    assert [row for row in unclear if not row["interval"][0] <= 0 <= row["interval"][1]] == []
    if checks < 3:  # Exactly on the line: that is not a find, so zero belongs in the range.
        assert any(row["p"] == 0.05 / checks for row in unclear)


def test_a_range_is_never_narrower_than_without_the_made_up_tasks() -> None:
    differences, tries = [3, 2, 0, 4, 1, 2, 3, 0, 2, 1], [6, 6, 5, 6, 4, 6, 6, 3, 6, 6]
    both = difference_interval(differences, tries)
    plain = stats._accepted(list(zip(differences, tries, strict=True)), 0.05)
    assert both and both[0] <= plain[0] < plain[1] <= both[1]
    # Six tasks can show nothing among three comparisons, so every gap is still possible.
    assert difference_interval([5] * 6, [6] * 6, 0.05 / 3) == (-1.0, 1.0)


def test_the_report_explains_a_difference_whose_range_touches_zero() -> None:
    part = _outcome(["no-check", CHECKS[0]], sweep(random.Random(1), ["no-check", CHECKS[0]]))
    row = part["against_no_check"]["success"][CHECKS[0]]
    row.update(gap=0.12, interval=(-0.01, 0.25), p=0.01, p_adjusted=0.03, found=True)

    def line() -> str:
        text = _outcome_text(part, {name: {"finished": 1, "planned": 1} for name in CONDITIONS})
        (found,) = [x for x in text if x.startswith("- ") and "right in full" in x]
        return found

    why = "The range touches zero because we make it wider than the test on purpose."
    assert "a difference. The second is 12 points higher" in line() and why in line()
    row["interval"] = (0.004, 0.25)  # Printed as +0, so a reader sees it touch zero.
    assert why in line()
    row["interval"] = (0.02, 0.25)
    assert "a difference." in line() and why not in line()
    row.update(interval=(-0.01, 0.25), found=False)
    assert "no difference shown" in line() and why not in line()
