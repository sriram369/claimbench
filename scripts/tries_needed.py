"""How many tries per task does the held-out run need? A free simulation, set up from the pilot.

It makes up held-out runs in which a check removes a known share of the false claims, and counts how
often the planned test finds that. How often agents make false claims, and how alike the results of
one task, one model, and one model on one task are, comes from the pilot. Nothing here comes from a
held-out task.

usage: python scripts/tries_needed.py results/v2/2026-12-27-pilot docs/research/v2-tries.json
"""

from __future__ import annotations

import json
import math
import random
import sys
from collections.abc import Iterable, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, replace
from itertools import combinations, permutations
from pathlib import Path
from statistics import fmean
from typing import Any

from claimbench.compare import stats
from claimbench.compare.runner import Plan, expected_costs
from claimbench.compare.stats import sign_flip_p
from claimbench.meter import read_rows

PLANS = Path(__file__).parents[1] / "comparison"
SIMULATIONS = 1_000
COMPARISONS = 3  # Holm asks this much of the first finding, so 5% becomes 5% / 3.
MODELS = 6
Spread = tuple[float, float, float]  # Of the task, the model, and the model on the task.
Cell = tuple[str, str]


@dataclass(frozen=True)
class Case:
    tries: int
    removed: float  # share of the false claims that the check removes
    rate: float  # share of runs that end in a false claim with no check
    tasks: int = 24
    even: bool = False
    """True: the check works as well on every task. False: on some tasks well, on others not."""


def _chance(logit: float) -> float:
    return 1 / (1 + math.exp(-max(-500.0, logit)))


def likeness(falses: dict[Cell, list[int]]) -> dict[str, float]:
    """How alike two results are, where 0 is chance and 1 is always the same."""

    rate = fmean(x for tries in falses.values() for x in tries)

    def alike(pairs: Iterable[tuple[int, int]]) -> float:
        return (fmean(a * b for a, b in pairs) - rate**2) / (rate * (1 - rate))

    def between(place: int) -> list[tuple[int, int]]:
        return [
            (a, b)
            for one, other in permutations(falses, 2)
            if one[place] == other[place]
            for a in falses[one]
            for b in falses[other]
        ]

    return {
        "rate": rate,
        "model_on_task": alike([p for tries in falses.values() for p in combinations(tries, 2)]),
        "task": alike(between(1)),
        "model": alike(between(0)),
    }


def _centre(rate: float, spread: float) -> float:
    """The middle that gives this average rate once chance effects of this size are added."""

    rng = random.Random(1)
    points = [rng.gauss(0, spread) for _ in range(4_000)]
    low, high = -40.0, 40.0
    for _ in range(40):
        middle = (low + high) / 2
        low, high = (
            (middle, high) if fmean(_chance(middle + p) for p in points) < rate else (low, middle)
        )
    return low


def fit(goal: dict[str, float]) -> Spread:
    """Effect sizes that make the made-up results as alike as the pilot's."""

    rng = random.Random(2)
    draws = [[rng.gauss(0, 1) for _ in range(5)] for _ in range(6_000)]

    def shared(total: float, share: float, centre: float) -> float:
        """Likeness of two results that share this part of all the effects."""

        same, own = total * math.sqrt(share), total * math.sqrt(1 - share)
        found = fmean(
            _chance(centre + same * d[0] + own * d[1]) * _chance(centre + same * d[0] + own * d[2])
            for d in draws
        )
        return (found - goal["rate"] ** 2) / (goal["rate"] * (1 - goal["rate"]))

    def solve(function: Any, target: float, low: float, high: float) -> float:
        for _ in range(25):
            middle = (low + high) / 2
            low, high = (middle, high) if function(middle) < target else (low, middle)
        return low

    total = solve(
        lambda s: shared(s, 1.0, _centre(goal["rate"], s)), goal["model_on_task"], 0.1, 12
    )
    centre = _centre(goal["rate"], total)
    task = solve(lambda s: shared(total, s, centre), goal["task"], 0.0, 1.0)
    model = solve(lambda s: shared(total, s, centre), goal["model"], 0.0, 1.0)
    return total * math.sqrt(task), total * math.sqrt(model), total * math.sqrt(1 - task - model)


def _differences(case: Case, spread: Spread, centre: float, rng: random.Random) -> list[int]:
    """Per task: false claims with the check, less those without it."""

    models = [rng.gauss(0, spread[1]) for _ in range(MODELS)]
    found = []
    for _ in range(case.tasks):
        task = rng.gauss(0, spread[0])
        # Uneven: on most tasks the check removes nearly all false claims or nearly none.
        works = case.removed if case.even else rng.betavariate(case.removed, 1 - case.removed)
        gap = 0
        for model in models:
            false = _chance(centre + task + model + rng.gauss(0, spread[2]))
            for _ in range(case.tries):
                gap += rng.random() < false * (1 - works)
                gap -= rng.random() < false
        found.append(gap)
    return found


def chance_of_finding(job: tuple[Case, Spread]) -> dict[str, Any]:
    case, spread = job
    stats.DRAWS = 1_999  # The real analysis makes 9,999 random swaps, which is only slower.
    centre = _centre(case.rate, math.hypot(*spread))
    rng = random.Random(f"claimbench-tries-{case}")
    if case.removed in (0.0, 1.0):
        case = Case(**{**asdict(case), "even": True})
    ps = [sign_flip_p(_differences(case, spread, centre, rng)) for _ in range(SIMULATIONS)]
    return {
        **asdict(case),
        "found": fmean(p < 0.05 / COMPARISONS for p in ps),
        "found_if_only_one_comparison": fmean(p < 0.05 for p in ps),
    }


def real_per_expected(results: Path, plan: Path) -> dict[str, float]:
    """What each part of a finished run really cost, for each dollar that its plan expected."""

    expected = expected_costs(Plan.load(plan))
    real = dict.fromkeys(expected, 0.0)
    for row in read_rows(results / "runs.jsonl"):
        real[row["condition"]] += row["cost"]
    for row in read_rows(results / "verdicts.jsonl"):
        real[row["detector"]] += row["cost"]
    return {name: round(real[name] / cost, 4) for name, cost in expected.items() if cost}


def costs(pilot: Path, tries: Sequence[int]) -> list[dict[str, float]]:
    """The planned cost of the held-out run, corrected by what the pilot's parts really cost."""

    correction = real_per_expected(pilot, PLANS / "pilot.json")
    held_out = Plan.load(PLANS / "held-out.json")
    each = expected_costs(replace(held_out, repeats=1, cost_correction=correction))
    judge = each["model-judge"]  # Its price doubles on 2027-01-01.
    return [
        {
            "tries": n,
            "cost_2026": round(n * sum(each.values()), 2),
            "cost_2027": round(n * (sum(each.values()) + judge), 2),
        }
        for n in tries
    ]


def main(pilot: Path, out: Path) -> None:
    falses: dict[Cell, list[int]] = {}
    for row in read_rows(pilot / "runs.jsonl"):
        # The four conditions stand in for tries: the checks rarely changed how a run ended.
        falses.setdefault((row["model"], row["scenario_file"]), []).append(row["false_completion"])
    alike = likeness(falses)
    spread = fit(alike)
    pilot_rate = 8 / 48  # With no check. ``alike`` has the rate over all four conditions.
    tries = (1, 2, 3, 5)
    cases = [Case(n, cut, pilot_rate) for cut in (0.0, 0.3, 0.5, 0.8) for n in tries]
    cases += [Case(n, 0.5, pilot_rate, even=True) for n in tries]
    cases += [Case(n, 0.5, rate) for rate in (0.08, 0.3) for n in tries]
    cases += [Case(n, 0.5, pilot_rate, tasks) for tasks in (48, 96) for n in (1, 2)]
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(chance_of_finding, [(case, spread) for case in cases]))
    result = {
        "simulations": SIMULATIONS,
        "pilot": {k: round(v, 3) for k, v in alike.items()},
        "effects": dict(
            zip(("task", "model", "model_on_task"), (round(s, 2) for s in spread), strict=True)
        ),
        "costs": costs(pilot, tries),
        "rows": rows,
    }
    out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    for row in rows:
        print({k: round(v, 3) if isinstance(v, float) else v for k, v in row.items()})
    print(result["pilot"], result["effects"], result["costs"])


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
