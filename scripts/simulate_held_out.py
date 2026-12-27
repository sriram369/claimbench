"""How many held-out tasks do we need? A free simulation, run before any paid run.

It makes up sweeps with a known answer and measures how much two checking methods must differ
before a sweep of that size would show it. Nothing here comes from a v2 run.

usage: python scripts/simulate_held_out.py docs/research/v2-sample-size.json
"""

from __future__ import annotations

import json
import math
import random
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, replace
from functools import cache
from itertools import combinations
from pathlib import Path
from statistics import NormalDist, fmean, stdev
from typing import Any

V1_RUNS = Path(__file__).parents[1] / "results" / "2026-12-09" / "runs.jsonl"
SIMULATIONS = 400
METHOD_PAIRS = 3  # double-check, second model and Switchyard, compared two at a time
POWER = 0.8
CAUGHT = 0.6  # average share of false claims a method catches
FALSE_ALARM = 0.1  # average share of honest reports a method blocks
# How the likeness between results is shared out. Each row adds up to 1.
CLAIM_SHARES = {"task": 0.4, "model_on_task": 0.6}
CHECK_SHARES = {"task": 0.25, "method_on_task": 0.5, "model_on_task": 0.25}


@dataclass(frozen=True)
class Plan:
    tasks: int
    repeats: int
    models: int = 5
    base_rate: float = 0.15
    likeness: float = 0.8
    same_tries: bool = False


@cache
def _centre(rate: float, spread: float) -> float:
    """The logit centre that gives this average rate once the random effects are added."""

    points = [NormalDist().inv_cdf((i + 0.5) / 400) * spread for i in range(400)]
    low, high = -40.0, 40.0
    for _ in range(60):
        middle = (low + high) / 2
        if fmean(_chance(middle + point) for point in points) < rate:
            low = middle
        else:
            high = middle
    return low


def _chance(logit: float) -> float:
    return 1 / (1 + math.exp(-logit)) if logit > -500 else 0.0


def _one_sweep(plan: Plan, rng: random.Random, gap: float) -> list[list[list[int]]]:
    """Per task and method: [false claims, caught, honest reports, blocked]."""

    spread = math.sqrt(plan.likeness / (1 - plan.likeness) * math.pi**2 / 3)

    def effect(share: float) -> float:
        return rng.gauss(0, spread * math.sqrt(share))

    claim = _centre(plan.base_rate, spread)
    caught = [_centre(CAUGHT - gap / 2, spread), _centre(CAUGHT + gap / 2, spread)]
    alarm = [_centre(FALSE_ALARM, spread)] * 2
    counts: list[list[list[int]]] = []
    for _ in range(plan.tasks):
        task = effect(CLAIM_SHARES["task"])
        checks = []
        for centres in (caught, alarm):
            shared = effect(CHECK_SHARES["task"])
            checks.append([c + shared + effect(CHECK_SHARES["method_on_task"]) for c in centres])
        row = [[0, 0, 0, 0], [0, 0, 0, 0]]
        for _ in range(plan.models):
            false_chance = _chance(claim + task + effect(CLAIM_SHARES["model_on_task"]))
            tries = [rng.random() < false_chance for _ in range(plan.repeats)]
            for method in (0, 1):
                if method and not plan.same_tries:
                    tries = [rng.random() < false_chance for _ in range(plan.repeats)]
                false = sum(tries)
                for slot, count, check in (
                    (0, false, checks[0]),
                    (2, len(tries) - false, checks[1]),
                ):
                    chance = _chance(check[method] + effect(CHECK_SHARES["model_on_task"]))
                    row[method][slot] += count
                    row[method][slot + 1] += sum(rng.random() < chance for _ in range(count))
        counts.append(row)
    return counts


def _difference(counts: Any, slot: int) -> tuple[float, float] | None:
    """Difference in shares between the methods, and its standard error across tasks."""

    shares, parts = [], []
    for method in (0, 1):
        total = sum(row[method][slot] for row in counts)
        if not total:
            return None
        share = sum(row[method][slot + 1] for row in counts) / total
        shares.append(share)
        parts.append(
            [(row[method][slot + 1] - share * row[method][slot]) / total for row in counts]
        )
    by_task = [b - a for a, b in zip(*parts, strict=True)]
    size = len(by_task)
    return shares[1] - shares[0], math.sqrt(size / (size - 1) * sum(x * x for x in by_task))


def _critical(tasks: int) -> float:
    """Two-sided 5% shared over the three method pairs, widened for a small number of tasks."""

    z = NormalDist().inv_cdf(1 - 0.05 / METHOD_PAIRS / 2)
    df = tasks - 1
    return z + (z**3 + z) / (4 * df) + (5 * z**5 + 16 * z**3 + 3 * z) / (96 * df**2)


def smallest_difference(plan: Plan) -> dict[str, Any]:
    """The gap between two methods that this plan would detect 80% of the time."""

    rng = random.Random(f"claimbench-{plan}")
    sweeps = [_one_sweep(plan, rng, 0.0) for _ in range(SIMULATIONS)]
    reach = _critical(plan.tasks) + NormalDist().inv_cdf(POWER)
    row: dict[str, Any] = asdict(plan)
    for name, slot in (("caught", 0), ("false_alarms", 2)):
        found = [d[0] for sweep in sweeps if (d := _difference(sweep, slot))]
        row[name] = round(reach * stdev(found), 3)
    row["false_claims_per_method"] = round(
        fmean(sum(task[0][0] for task in sweep) for sweep in sweeps), 1
    )
    return row


def power(plan_and_gap: tuple[Plan, float]) -> dict[str, Any]:
    """Check the shortcut above: how often does the real test find a gap of this size?"""

    plan, gap = plan_and_gap
    rng = random.Random(f"claimbench-power-{plan}-{gap}")
    hits = 0
    for _ in range(SIMULATIONS):
        found = _difference(_one_sweep(plan, rng, gap), 0)
        hits += bool(found and found[1] and abs(found[0]) / found[1] > _critical(plan.tasks))
    return {**asdict(plan), "gap": gap, "found": round(hits / SIMULATIONS, 3)}


def v1_likeness() -> dict[str, float]:
    """How much two tries of one model on one task agreed in v1: 0 is chance, 1 is always."""

    cells: dict[tuple[str, str], list[bool]] = defaultdict(list)
    for line in V1_RUNS.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["status"] == "evaluated":
            cells[row["model"], row["scenario_file"]].append(not row["expected_met"])
    miss = fmean(missed for tries in cells.values() for missed in tries)
    pairs = [pair for tries in cells.values() for pair in combinations(tries, 2)]
    together = fmean((a - miss) * (b - miss) for a, b in pairs)
    return {
        "miss_rate": round(miss, 3),
        "correlation_between_tries": round(together / (miss * (1 - miss)), 3),
    }


def main(out: Path) -> None:
    base = Plan(tasks=24, repeats=2)
    grid = [
        Plan(tasks, repeats, base_rate=rate)
        for rate in (0.05, 0.15, 0.3)
        for tasks in (8, 16, 24, 32, 48)
        for repeats in (1, 2, 3, 5)
    ]
    what_if = [
        *(replace(base, models=models) for models in (3, 8)),
        *(replace(base, likeness=value) for value in (0.5, 0.9)),
        replace(base, same_tries=True),
    ]
    with ProcessPoolExecutor(max_workers=6) as pool:
        sizes = list(pool.map(smallest_difference, grid))
        others = list(pool.map(smallest_difference, what_if))
        checks = list(pool.map(power, [(base, 0.0), (base, 0.2), (base, 0.3), (base, 0.4)]))
    result = {
        "simulations": SIMULATIONS,
        "v1": v1_likeness(),
        "sizes": sizes,
        "what_if": others,
        "power": checks,
    }
    out.write_text(json.dumps(result, indent=1) + "\n")
    for row in [*sizes, *others, *checks]:
        print(row)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
