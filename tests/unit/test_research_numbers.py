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
