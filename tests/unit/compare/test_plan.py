"""Plans, the freeze before the held-out run, and starting one exact Switchyard version."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from claimbench.compare.conditions import (
    CONDITIONS,
    READ_BACK,
    Gateway,
    gateway_config,
    running_gateway,
)
from claimbench.compare.runner import (
    FREEZE_RECORD,
    Plan,
    check_frozen,
    expected_costs,
    freeze,
)
from claimbench.meter import Price, StopRun

ROOT = Path(__file__).parents[3]
PLANS = sorted((ROOT / "comparison").glob("*.json"))


def git(folder: Path, *arguments: str) -> str:
    identity = ("-c", "user.name=t", "-c", "user.email=t@example.test")
    command = ["git", "-C", str(folder), *identity, *arguments]
    return subprocess.run(command, capture_output=True, text=True, check=True).stdout.strip()


@pytest.mark.parametrize("path", PLANS, ids=lambda path: path.stem)
def test_the_published_plans(path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(ROOT)
    plan = Plan.load(path)
    published = json.loads((ROOT / "docs/research/v2-prices.json").read_text())["models"]
    assert {name: (p.input, p.output) for name, p in plan.prices.items()} == {
        name: (published[name]["input"], published[name]["output"]) for name in plan.prices
    }
    # The highest cost leaves room for agents that wander, but not for a surprise.
    expected = sum(expected_costs(plan).values())
    assert 1.5 * expected < plan.limit_usd < 3 * expected
    assert len(plan.switchyard) == 40
    # The judge comes from a maker with no agent in the comparison.
    if "model-judge" in plan.detectors:
        makers = {model.split("/")[0] for model in plan.models}
        assert plan.judge_model.split("/")[0] not in makers


def test_the_main_models_follow_the_rule(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every v1 model whose estimated cost per held-out run is under one cent."""

    costs = json.loads((ROOT / "docs/research/v2-cost.json").read_text())["models"]
    cheap = {name for name, row in costs.items() if row["held_out"]["cost_per_run"] < 0.01}
    for name in ("pilot", "held-out"):
        assert set(Plan.load(ROOT / f"comparison/{name}.json").models) == cheap


def test_plans_with_mistakes_are_refused(tmp_path: Path) -> None:
    good = json.loads((ROOT / "comparison/pilot.json").read_text())
    for change in (
        {"conditions": ["no-check", "magic"]},
        {"models": ["maker/unpriced"]},
        {"conditions": ["double-check"]},  # The detectors need the no-check runs.
    ):
        path = tmp_path / "plan.json"
        path.write_text(json.dumps({**good, **change}))
        with pytest.raises(ValueError):
            Plan.load(path)


def test_the_order_of_runs_is_mixed_but_fixed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(ROOT)
    plan = Plan.load(ROOT / "comparison/pilot.json")
    order = [work.key for work in plan.work()]
    assert order == [work.key for work in plan.work()]
    assert len(set(order)) == len(order) == 4 * 6 * 8
    assert len({key.split("|")[0] for key in order[:20]}) > 1


def test_the_held_out_run_needs_an_unchanged_freeze(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("comparison", "schemas", "scenarios/v2", "src/claimbench/compare"):
        shutil.copytree(ROOT / name, tmp_path / name, ignore=shutil.ignore_patterns("__pycache__"))
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "start")
    held_out = Plan.load(tmp_path / "comparison/held-out.json")
    pilot = Plan.load(tmp_path / "comparison/pilot.json")
    check_frozen(pilot, tmp_path)
    with pytest.raises(StopRun, match="freeze"):
        check_frozen(held_out, tmp_path)
    assert freeze(tmp_path) == tmp_path / FREEZE_RECORD
    check_frozen(held_out, tmp_path)
    with pytest.raises(StopRun, match="exists already"):
        freeze(tmp_path)
    changed = tmp_path / "src/claimbench/compare/detectors.py"
    changed.write_text(changed.read_text() + "# a small change\n")
    with pytest.raises(StopRun, match=r"changed since the freeze.*detectors\.py"):
        check_frozen(held_out, tmp_path)
    # Another way to write the same folder does not get around it.
    with pytest.raises(StopRun):
        check_frozen(replace(held_out, tasks="./scenarios/v2/held-out/"), tmp_path)


def test_only_the_check_differs_between_conditions() -> None:
    prices = {"m": Price(1, 2)}
    plain, read_back = (
        gateway_config("http://127.0.0.1:1", prices, read_back=value) for value in (False, True)
    )
    assert read_back["claim_check"].pop("read_back") == READ_BACK
    assert plain == read_back
    assert plain["cache"] == {"enabled": False}
    assert [c.verify for c in CONDITIONS.values()] == ["off", "off", "enforce", "enforce"]
    assert [bool(c.instruction) for c in CONDITIONS.values()] == [False, True, False, False]


def test_every_tool_that_changes_something_can_be_read_back() -> None:
    from claimbench.adapters.tools import TOOL_SPECS

    names = {name.replace(".", "__") for name in TOOL_SPECS}
    looks = {n for n in names if n.split("__")[1].startswith(("list", "read", "get"))}
    assert set(READ_BACK) == names - looks
    assert {reader for readers in READ_BACK.values() for reader in readers} <= looks


def test_switchyard_is_taken_from_the_commit_not_the_folder(tmp_path: Path) -> None:
    repository = tmp_path / "switchyard"
    (repository / "src").mkdir(parents=True)
    (repository / ".venv/bin").mkdir(parents=True)
    (repository / ".venv/bin/python").symlink_to(sys.executable)
    source = repository / "src/version.txt"
    source.write_text("committed")
    git(repository, "init", "-q")
    git(repository, "add", "src")
    git(repository, "commit", "-qm", "start")
    commit = git(repository, "rev-parse", "HEAD")
    source.write_text("unfinished work")
    gateway = Gateway.at_commit(repository, commit, tmp_path / "gw")
    assert (Path(gateway.environment["PYTHONPATH"]) / "version.txt").read_text() == "committed"
    assert source.read_text() == "unfinished work"
    with pytest.raises(StopRun, match="has no commit"):
        Gateway.at_commit(repository, "0" * 40, tmp_path / "gw")


def test_a_gateway_that_does_not_start_is_reported(tmp_path: Path) -> None:
    broken = Gateway((sys.executable, "-c", "raise SystemExit('broken')"))
    with (
        pytest.raises(RuntimeError, match=r"did not start; see .*gw\.log"),
        running_gateway(broken, {}, tmp_path, "gw"),
    ):
        pass
