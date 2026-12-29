"""The statistics of the comparison. Tasks are the unit: tries on one task are not independent.

Tests flip signs. If two methods are equally good, then on each task it is chance which of the two
came out ahead. So we swap the two on random tasks, many times, and count how often that gives a
difference at least as large as the real one. This needs no assumption about how alike tries are.
"""

from __future__ import annotations

import math
import random
from collections.abc import Mapping, Sequence
from functools import cache
from itertools import product
from operator import mul
from statistics import NormalDist

EXACT_UP_TO = 14
DRAWS = 9_999


@cache
def _flips(size: int) -> Sequence[Sequence[int]]:
    """Every way to swap the two methods on ``size`` tasks, or many random ways if too many."""

    if size <= EXACT_UP_TO:
        return list(product((1, -1), repeat=size))
    rng = random.Random(20261227)
    drawn = [[1] * size]  # The real result is one of the possible ones.
    drawn += [[1 if rng.getrandbits(1) else -1 for _ in range(size)] for _ in range(DRAWS)]
    return drawn


def sign_flip_p(differences: Sequence[float]) -> float:
    """Two-sided p-value for per-task differences that should be zero on average."""

    moved = [d for d in differences if d != 0]
    seen = abs(math.fsum(moved)) - 1e-9
    hits = [abs(sum(map(mul, signs, moved))) >= seen for signs in _flips(len(moved))]
    return sum(hits) / len(hits)


def holm(p_values: Mapping[str, float]) -> dict[str, float]:
    """Adjust p-values for having asked several questions at once."""

    adjusted: dict[str, float] = {}
    highest = 0.0
    ordered = sorted(p_values.items(), key=lambda item: item[1])
    for rank, (name, p) in enumerate(ordered):
        highest = max(highest, min(1.0, (len(ordered) - rank) * p))
        adjusted[name] = highest
    return adjusted


def share_interval(
    counts: Sequence[tuple[int, int]], confidence: float = 0.95
) -> tuple[float, float] | None:
    """Interval for a share, from (hits, tries) per task.

    A Wilson interval on fewer tries than we really made: the more alike tries on one task are,
    the less each of them counts. When all tries agree, only the number of tasks counts.
    """

    used = [(hits, tries) for hits, tries in counts if tries]
    total = sum(tries for _, tries in used)
    if not used:
        return None
    share = sum(hits for hits, _ in used) / total
    tasks = len(used)
    effective = float(tasks)
    if 0 < share < 1 and tasks > 1:
        spread = sum((hits - share * tries) ** 2 for hits, tries in used)
        variance = tasks / (tasks - 1) * spread / total**2
        likeness = share * (1 - share) / variance if variance > 0 else math.inf
        effective = min(float(total), max(1.0, likeness))
    z = NormalDist().inv_cdf(0.5 + confidence / 2)
    if tasks > 1:  # Few tasks make the spread itself uncertain, so use a wider t value.
        df = tasks - 1
        z = z + (z**3 + z) / (4 * df) + (5 * z**5 + 16 * z**3 + 3 * z) / (96 * df**2)
    middle = share + z * z / (2 * effective)
    margin = z * math.sqrt(share * (1 - share) / effective + z * z / (4 * effective**2))
    scale = 1 + z * z / effective
    return max(0.0, (middle - margin) / scale), min(1.0, (middle + margin) / scale)


def difference_interval(
    differences: Sequence[float], weights: Sequence[float], alpha: float = 0.05
) -> tuple[float, float] | None:
    """Interval for a difference in shares: every true gap that the sign-flip test would accept.

    ``differences`` are per-task differences in counts, and ``weights`` are the tries they come
    from. A true gap of 10 points means 0.1 more per try on every task. ``alpha`` is how often the
    interval may miss the true gap: 0.05 gives a 95% interval.

    Tasks that all agree would give a range of no width, as if we were certain. So we do it a second
    time with two made-up tasks, one try above the measured gap and one try below it, and the
    range covers both. The idea is from Bonett and Price (2012). The made-up tasks lie around the
    measured gap and not around zero, so on their own they could push zero out of the range.

    If the test finds nothing, zero is always in the range. The test leaves out tasks with no
    difference, so with many tasks it draws other random swaps, and could otherwise just disagree.
    """

    pairs = [(d, w) for d, w in zip(differences, weights, strict=True) if w]
    if not pairs:
        return None
    size = math.fsum(w for _, w in pairs) / len(pairs)
    middle = math.fsum(d for d, _ in pairs) / len(pairs)
    ranges = [
        _accepted(pairs, alpha),
        _accepted([*pairs, (middle + 1, size), (middle - 1, size)], alpha),
    ]
    if sign_flip_p(differences) >= alpha:
        ranges.append((0.0, 0.0))
    return min(low for low, _ in ranges), max(high for _, high in ranges)


def _accepted(pairs: Sequence[tuple[float, float]], alpha: float) -> tuple[float, float]:
    """The lowest and the highest true gap that the test accepts, from (difference, tries)."""

    gaps, tries = [d for d, _ in pairs], [w for _, w in pairs]
    total, weight = math.fsum(gaps), math.fsum(tries)
    lows, highs = [], []
    # A swap is at least as extreme as the real result for every true gap between two points.
    for signs in _flips(len(pairs)):
        moved, tried = sum(map(mul, signs, gaps)), sum(map(mul, signs, tries))
        if weight - abs(tried) < 1e-9:  # Nothing or everything swapped: extreme for every gap.
            ends = (-1.0, 1.0)
        else:
            ends = ((total - moved) / (weight - tried), (total + moved) / (weight + tried))
        lows.append(min(ends))
        highs.append(max(ends))
    skip = int(alpha * len(lows))
    return max(-1.0, sorted(lows)[skip]), min(1.0, sorted(highs, reverse=True)[skip])
