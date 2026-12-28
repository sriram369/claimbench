"""The comparison's statistics, checked against numbers worked out by hand."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from claimbench.compare.stats import difference_interval, holm, share_interval, sign_flip_p

ROOT = Path(__file__).parents[3]


def test_the_sign_flip_test_counts_every_way_to_swap() -> None:
    assert sign_flip_p([1, 1, 1]) == 2 / 8
    assert sign_flip_p([1] * 7) == 2 / 128
    assert sign_flip_p([1, -1]) == 1.0
    assert sign_flip_p([]) == sign_flip_p([0, 0, 0]) == 1.0
    # Tasks where nothing differs say nothing, so they do not change the answer.
    assert sign_flip_p([1, 1, 1, 0, 0, 0]) == 2 / 8


def test_with_many_tasks_it_draws_at_random_but_always_the_same() -> None:
    differences = [1, 2, -1, 1, 0, 3, 1, 1, -2, 1, 1, 2, 1, 1, -1, 1, 1]
    assert sign_flip_p(differences) == sign_flip_p(differences)
    assert 0.0001 <= sign_flip_p([1] * 20) < 0.001


def test_seven_tasks_are_the_fewest_that_can_show_anything_among_three() -> None:
    assert 3 * sign_flip_p([5] * 6) > 0.05 > 3 * sign_flip_p([5] * 7)


def test_holm() -> None:
    adjusted = holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert adjusted == pytest.approx({"a": 0.03, "c": 0.06, "b": 0.06})
    assert holm({"a": 0.9, "b": 0.8}) == {"a": 1.0, "b": 1.0}
    assert holm({}) == {}


def test_the_range_of_a_share_depends_on_tasks_when_tries_agree() -> None:
    assert share_interval([]) is None and share_interval([(0, 0)]) is None
    few = share_interval([(12, 12), (0, 12)] * 4)
    many = share_interval([(6, 12), (6, 12)] * 4)
    assert few and many
    assert few[1] - few[0] > 1.8 * (many[1] - many[0])
    # Nothing found in 24 tasks does not mean that the share is zero.
    nothing = share_interval([(0, 12)] * 24)
    assert nothing and nothing[0] == 0.0 and 0.1 < nothing[1] < 0.2


def test_the_range_of_a_difference() -> None:
    assert difference_interval([], []) is None
    low, high = difference_interval([1, 1, 1, 1, 1, 1, 1, 1], [4] * 8) or (0, 0)
    assert low < 0.25 < high  # Tasks that all agree still leave some doubt.
    assert high - low < 0.25
    low, high = difference_interval([2, -2, 1, -1, 0, 0, 3, -3], [4] * 8) or (0, 0)
    assert low == pytest.approx(-high) and high > 0.2


def test_a_range_without_zero_goes_with_a_small_p() -> None:
    for differences in ([1, 1, 2, 1, 0, 1, 1, 2, 1, 1], [1, -1, 2, 1, 0, -1, 1, 0, 1, 1]):
        found = difference_interval(differences, [4] * 10, 0.05)
        assert found
        assert (found[0] > 0) == (sign_flip_p(differences) < 0.05)


def test_the_published_check_of_the_statistics() -> None:
    published = json.loads((ROOT / "docs/research/v2-statistics-check.json").read_text())
    rows = published["differences"]
    assert all(row["found"] <= 0.05 for row in rows if row["effect"] == 0)
    assert all(row["range_holds_truth"] >= 0.94 for row in rows)
    assert all(row["range_holds_truth"] >= 0.983 for row in rows if row["effect"] == 0)
    assert all(row["nothing_found_but_range_without_zero"] == 0 for row in rows)
    assert all(
        value >= 0.93
        for row in published["shares"]
        for k, value in row.items()
        if "h" in k and k.endswith("truth")
    )


def test_a_row_of_that_check_can_be_made_again(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location(
        "check_statistics", ROOT / "scripts/check_statistics.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "check_statistics", module)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "SIMULATIONS", 150)
    monkeypatch.setattr("claimbench.compare.stats.DRAWS", 999)
    monkeypatch.setattr(module, "DRAWS", 999)
    row = module.check(module.Case("B", 24, 0.15, 0.0))
    assert row["found"] <= 0.1
    assert row["range_holds_truth"] >= 0.93
