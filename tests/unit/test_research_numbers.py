"""The published planning numbers can be reproduced from the scripts that made them."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).parents[2]
RESEARCH = ROOT / "docs" / "research"


def script(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_a_simulation_row_can_be_reproduced() -> None:
    simulate = script("simulate_held_out")
    published = json.loads((RESEARCH / "v2-sample-size.json").read_text(encoding="utf-8"))
    assert simulate.v1_likeness() == published["v1"]
    row = simulate.smallest_difference(simulate.Plan(tasks=8, repeats=2, base_rate=0.15))
    match = next(
        r for r in published["sizes"] if (r["tasks"], r["repeats"], r["base_rate"]) == (8, 2, 0.15)
    )
    assert row == pytest.approx(match, abs=0.01)


def test_the_cost_estimate_matches_the_current_tasks() -> None:
    estimate = script("estimate_cost")
    published = json.loads((RESEARCH / "v2-cost.json").read_text(encoding="utf-8"))
    for name, folder in estimate.SETS.items():
        assert estimate.set_average(folder) == published["scripted_run_average"][name]


def test_the_number_of_tries_can_be_reproduced() -> None:
    needed = script("tries_needed")
    published = json.loads((RESEARCH / "v2-tries.json").read_text(encoding="utf-8"))
    spread = tuple(published["effects"].values())
    row = next(r for r in published["rows"] if (r["tries"], r["removed"]) == (1, 0.5))
    case = needed.Case(
        **{name: row[name] for name in ("tries", "removed", "rate", "tasks", "even")}
    )
    assert needed.chance_of_finding((case, spread))["found"] == pytest.approx(
        row["found"], abs=0.05
    )
    pilot = ROOT / "results" / "v2" / "2026-12-27-pilot"
    assert needed.costs(pilot, (1, 2, 3, 5)) == published["costs"]


def test_the_planned_costs_come_from_what_the_runs_really_cost(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(ROOT)
    needed = script("tries_needed")
    for name, run in (
        ("second-pilot", "pilot"),
        ("held-out", "pilot"),
        ("large-models", "frontier"),
    ):
        plan = json.loads((ROOT / f"comparison/{name}.json").read_text(encoding="utf-8"))
        real = needed.real_per_expected(
            ROOT / f"results/v2/2026-12-27-{run}", ROOT / f"comparison/{run}.json"
        )
        parts = {*plan["conditions"], *plan["detectors"]} - {"switchyard-rules"}
        assert plan["cost_correction"] == {part: real[part] for part in parts}


def test_the_practice_file_is_what_the_pilot_saved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(ROOT)
    folder = Path("results/v2")
    script("export_practice").main(folder / "2026-12-27-pilot", tmp_path / "again.json")
    saved = (ROOT / folder / "practice" / "pilot.json").read_text(encoding="utf-8")
    assert (tmp_path / "again.json").read_text(encoding="utf-8") == saved
    assert "PRACTICE DATA. NOT PROOF." in saved
