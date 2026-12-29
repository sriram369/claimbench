"""Do the comparison's own statistics work? A free check on made-up sweeps with a known answer.

1. With no true gap, how often does the test claim one? It should be 5% or less.
2. With a true gap, how often is it found?
3. How often does the range contain the true gap? One range should do so 98.3% of the time, so that
   three ranges hold together 95% of the time.
4. How often do the range and the test disagree about zero? If nothing is found, zero must be in
   the range. The other way round may happen, because the range is wider on purpose.

It uses the same made-up sweeps as simulate_held_out.py. Nothing here comes from a v2 run.

usage: python scripts/check_statistics.py docs/research/v2-statistics-check.json
"""

from __future__ import annotations

import json
import random
import sys
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from simulate_held_out import CAUGHT, Plan, _one_sweep

from claimbench.compare import stats
from claimbench.compare.stats import difference_interval, share_interval, sign_flip_p

SIMULATIONS = 1_000
DRAWS = 1_999  # Random swaps per test. The real analysis makes 9,999, which is only slower.
COMPARISONS = 3  # Holm asks this much of the first finding, so 5% becomes 5% / 3.
Pairs = list[tuple[int, int]]


@dataclass(frozen=True)
class Case:
    part: str  # "A": two detectors on the same runs. "B": new runs with and without a check.
    tasks: int
    base_rate: float  # share of runs that end in a false claim when nothing is checked
    effect: float  # A: gap in share caught. B: share of false claims that the check removes.
    likeness: float = 0.8


def _pairs(case: Case, tasks: int, rng: random.Random) -> Pairs:
    """Per task: the difference in counts, and the tries it comes from."""

    plan = Plan(
        tasks,
        repeats=2,
        models=6,
        base_rate=case.base_rate,
        likeness=case.likeness,
        same_tries=case.part == "A",
    )
    if case.part == "A":
        sweep = _one_sweep(plan, rng, case.effect)
        return [(second[1] - first[1], first[0]) for first, second in sweep]
    sweep = _one_sweep(plan, rng, 2 * (case.effect - CAUGHT) if case.effect else 0.0)
    tries = plan.models * plan.repeats
    stopped = [second[1] if case.effect else 0 for _, second in sweep]
    return [
        (second[0] - gone - first[0], tries)
        for (first, second), gone in zip(sweep, stopped, strict=True)
    ]


def _pooled(pairs: Sequence[tuple[int, int]]) -> float:
    return sum(d for d, _ in pairs) / max(1, sum(n for _, n in pairs))


def check(case: Case) -> dict[str, Any]:
    stats.DRAWS = DRAWS
    truth = _pooled(_pairs(case, 20_000, random.Random(f"truth-{case}")))
    if not case.effect:
        truth = 0.0
    rng = random.Random(f"claimbench-statistics-{case}")
    alone = adjusted = inside = usable = left_out = touches = 0
    width = 0.0
    for _ in range(SIMULATIONS):
        pairs = _pairs(case, case.tasks, rng)
        found = difference_interval(
            [d for d, _ in pairs], [n for _, n in pairs], 0.05 / COMPARISONS
        )
        if found is None:
            continue  # No false claim in the whole sweep: the report says "nothing to compare".
        p = sign_flip_p([d for d, _ in pairs])
        usable += 1
        alone += p < 0.05
        adjusted += p < 0.05 / COMPARISONS
        inside += found[0] <= truth <= found[1]
        zero = found[0] <= 0 <= found[1]
        left_out += p >= 0.05 / COMPARISONS and not zero
        touches += p < 0.05 / COMPARISONS and zero
        width += found[1] - found[0]
    return {
        "part": case.part,
        "tasks": case.tasks,
        "false_claim_rate": case.base_rate,
        "likeness": case.likeness,
        "effect": case.effect,
        "true_gap": round(truth, 3),
        "found": round(alone / usable, 3),
        "found_adjusted": round(adjusted / usable, 3),
        "range_holds_truth": round(inside / usable, 3),
        "nothing_found_but_range_without_zero": left_out,
        "found_but_range_with_zero": touches,
        "average_range_width": round(width / usable, 3),
    }


def check_share(case: Case) -> dict[str, Any]:
    """The range around one share: of runs that end in a false claim, and of those caught."""

    def counts(tasks: int, rng: random.Random) -> list[tuple[Pairs, Pairs]]:
        plan = Plan(tasks, 2, 6, case.base_rate, case.likeness)
        return [
            ([(row[0][0], 12)], [(row[0][1], row[0][0])])  # 6 models x 2 tries
            for row in _one_sweep(plan, rng, 0.0)
        ]

    row: dict[str, Any] = {"tasks": case.tasks, "false_claim_rate": case.base_rate}
    many = counts(20_000, random.Random(f"share-truth-{case}"))
    rng = random.Random(f"claimbench-share-{case}")
    sweeps = [counts(case.tasks, rng) for _ in range(SIMULATIONS)]
    for slot, name in ((0, "false_claims"), (1, "caught")):
        truth = _pooled([pair for task in many for pair in task[slot]])
        ranges = [share_interval([p for task in sweep for p in task[slot]]) for sweep in sweeps]
        usable = [r for r in ranges if r]
        row[f"{name}_range_holds_truth"] = round(
            sum(low <= truth <= high for low, high in usable) / len(usable), 3
        )
    return row


def main(out: Path) -> None:
    rates = (0.05, 0.15, 0.3)
    cases = [Case(part, 24, rate, 0.0) for part in "AB" for rate in rates]
    cases += [Case(part, 24, 0.15, 0.0, likeness=x) for part in "AB" for x in (0.5, 0.9)]
    cases += [Case(part, 8, 0.15, 0.0) for part in "AB"]
    cases += [Case("A", 24, rate, gap) for rate in rates for gap in (0.2, 0.4, 0.6)]
    cases += [Case("B", 24, rate, cut) for rate in rates for cut in (0.3, 0.6, 0.9)]
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(check, cases))
        shares = list(pool.map(check_share, [Case("share", 24, rate, 0.0) for rate in rates]))
    result = {"simulations": SIMULATIONS, "differences": rows, "shares": shares}
    out.write_text(json.dumps(result, indent=1) + "\n")
    for row in [*rows, *shares]:
        print(row)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
