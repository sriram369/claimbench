"""Plans, the freeze before the held-out run, and starting one exact Switchyard version."""

from __future__ import annotations

import json
import os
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
    frozen_hashes,
    spent_before,
)
from claimbench.meter import Price, StopRun, read_rows, spent_in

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
    if path.stem != "smoke":  # It ran before gpt-oss-20b moved to another place.
        assert plan.prices == {name: Price(**published[name]) for name in plan.prices}
    # The highest cost leaves room for agents that wander, but not for a surprise.
    expected = sum(expected_costs(plan).values())
    if path.stem in (
        "smoke",
        "smoke-switchyard",
        "smoke-gpt-oss",
        "frontier",
    ):  # They share one limit with the pilot.
        assert expected < plan.limit_usd - spent_in(ROOT / plan.earlier_runs[0])
    else:
        assert 1.5 * expected < plan.limit_usd < 3.5 * expected
    # Only the second pilot may still wait for its version. Until then it cannot run.
    assert len(plan.switchyard) == 40 or (path.stem == "second-pilot" and not plan.switchyard)
    # The judge comes from a maker with no agent in the comparison.
    if "model-judge" in plan.detectors:
        makers = {model.split("/")[0] for model in plan.models}
        assert plan.judge_model.split("/")[0] not in makers


def test_the_pilot_and_the_frontier_look_count_all_money_spent_before() -> None:
    """They share one limit of $3 with everything that ran before them."""

    spent = {str(p.parent.relative_to(ROOT)) for p in ROOT.glob("results/v2/*/calls.jsonl")}
    pilot = Plan.load(ROOT / "comparison/pilot.json")
    frontier = Plan.load(ROOT / "comparison/frontier.json")
    own = "results/v2/2026-12-27-pilot"
    assert pilot.limit_usd == 3.0
    assert 1.69 < frontier.limit_usd - spent_before(frontier) <= 1.70
    # The rehearsal and the two final runs came later, each with its own limit.
    names = ("2026-12-27-second-pilot", "2026-12-27-held-out", "2026-12-28-large-models")
    later = {own, own.replace("pilot", "frontier"), *(f"results/v2/{name}" for name in names)}
    assert set(pilot.earlier_runs) >= spent - later
    assert set(frontier.earlier_runs) == {*pilot.earlier_runs, own}


def test_the_main_models_follow_the_rule(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every v1 model whose estimated cost per held-out run is under one cent."""

    costs = json.loads((ROOT / "docs/research/v2-cost.json").read_text())["models"]
    cheap = {name for name, row in costs.items() if row["held_out"]["cost_per_run"] < 0.01}
    for name in ("pilot", "held-out"):
        assert set(Plan.load(ROOT / f"comparison/{name}.json").models) == cheap


def test_the_held_out_run_uses_the_switchyard_that_was_tried_last() -> None:
    last, held_out, large = (
        Plan.load(ROOT / f"comparison/{name}.json").switchyard
        for name in ("second-pilot", "held-out", "large-models")
    )
    assert held_out == large
    assert last in ("", held_out)  # Empty: not chosen yet, and nothing can be frozen.


def test_large_models_are_never_mixed_with_the_small_ones() -> None:
    held_out = Plan.load(ROOT / "comparison/held-out.json")
    large = Plan.load(ROOT / "comparison/large-models.json")
    assert not {*held_out.models} & {*large.models}
    assert (large.tasks, large.conditions, large.repeats) == (held_out.tasks, ("no-check",), 1)
    assert large.models == Plan.load(ROOT / "comparison/frontier.json").models


def test_the_chosen_models_got_every_practice_task_right() -> None:
    """The rule for ``picked``: all 8 right with no check. Nobody may choose them by taste."""

    right: dict[str, int] = {}
    for row in read_rows(ROOT / "results/v2/2026-12-27-pilot/runs.jsonl"):
        if row["condition"] == "no-check":
            right[row["model"]] = right.get(row["model"], 0) + row["expected_met"]
    held_out = Plan.load(ROOT / "comparison/held-out.json")
    assert {*held_out.picked} == {model for model, count in right.items() if count == 8}


def test_plans_with_mistakes_are_refused(tmp_path: Path) -> None:
    good = json.loads((ROOT / "comparison/pilot.json").read_text())
    for change in (
        {"conditions": ["no-check", "magic"]},
        {"models": ["maker/unpriced"]},
        {"conditions": ["double-check"]},  # The detectors need the no-check runs.
        {"picked": ["maker/not-in-this-plan"]},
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


def test_the_tasks_and_plans_are_still_as_they_were_frozen() -> None:
    """Both final runs are done, so the program may change now. What they were asked may not."""

    frozen = json.loads((ROOT / FREEZE_RECORD).read_text())["files"]
    now = frozen_hashes(ROOT)
    fixed = {name for name in {*frozen, *now} if not name.startswith("src/")}
    assert len(fixed) > 50
    assert {name for name in fixed if frozen.get(name) != now.get(name)} == set()


def test_the_held_out_run_needs_an_unchanged_freeze(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("comparison", "schemas", "scenarios/v2", "src/claimbench/compare"):
        skip = shutil.ignore_patterns("__pycache__", "frozen")
        shutil.copytree(ROOT / name, tmp_path / name, ignore=skip)
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "start")
    # Nothing can be frozen while a plan still waits for its Switchyard version.
    second = tmp_path / "comparison/second-pilot.json"
    content = json.loads(second.read_text())
    second.write_text(json.dumps({**content, "switchyard": ""}))
    with pytest.raises(StopRun, match=r"no Switchyard commit yet in second-pilot\.json"):
        freeze(tmp_path)
    second.write_text(json.dumps({**content, "switchyard": "0" * 40}))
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


@pytest.fixture
def switchyard(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A small Switchyard repository, and a stand-in for uv that installs nothing."""

    repository = tmp_path / "switchyard"
    (repository / "src").mkdir(parents=True)
    for name in ("src/version.txt", "pyproject.toml", "uv.lock", ".python-version"):
        (repository / name).write_text("committed")
    git(repository, "init", "-q")
    git(repository, "add", ".")
    git(repository, "commit", "-qm", "start")
    programs = tmp_path / "programs"
    programs.mkdir()
    uv = programs / "uv"
    uv.write_text(
        '#!/bin/sh\nmkdir -p "$UV_PROJECT_ENVIRONMENT/bin"\ncd "$UV_PROJECT_ENVIRONMENT"\n'
        '(echo "$@"; env) >../asked.txt\n'
        f'printf \'#!/bin/sh\\nexec "{sys.executable}" "$@"\\n\' >bin/python\n'
        "chmod +x bin/python\n"
    )
    uv.chmod(0o755)
    monkeypatch.setenv("PATH", str(programs), prepend=os.pathsep)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test-secret")
    return repository


def test_switchyard_and_its_libraries_come_from_the_commit(
    switchyard: Path, tmp_path: Path
) -> None:
    commit = git(switchyard, "rev-parse", "HEAD")
    for name in ("src/version.txt", "uv.lock"):
        (switchyard / name).write_text("unfinished work")
    gateway = Gateway.at_commit(switchyard, commit, tmp_path / "gw")
    source = Path(gateway.environment["PYTHONPATH"])
    assert (source / "version.txt").read_text() == "committed"
    assert (source.parent / "uv.lock").read_text() == "committed"
    assert (switchyard / "uv.lock").read_text() == "unfinished work"
    # The environment is new, has exactly the locked libraries, and was made without the key.
    assert Path(gateway.command[0]).is_relative_to(source.parent / ".venv")
    asked = (source.parent / "asked.txt").read_text()
    assert "--frozen" in asked and "--no-build" in asked and "sk-test-secret" not in asked
    assert gateway.versions["commit"] == commit
    assert gateway.versions["python"].startswith("3.")
    assert "pytest" in gateway.versions["libraries"]
    assert Gateway.at_commit(switchyard, commit, tmp_path / "gw") == gateway
    with pytest.raises(StopRun, match="has no commit"):
        Gateway.at_commit(switchyard, "0" * 40, tmp_path / "gw")


def test_a_missing_or_failing_uv_is_explained(
    switchyard: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    commit = git(switchyard, "rev-parse", "HEAD")
    (tmp_path / "programs/uv").write_text("#!/bin/sh\necho no network >&2\nexit 1\n")
    with pytest.raises(StopRun, match="could not install Switchyard's libraries: no network"):
        Gateway.at_commit(switchyard, commit, tmp_path / "gw")
    monkeypatch.setattr("shutil.which", lambda _: None)
    with pytest.raises(StopRun, match="needs uv"):
        Gateway.at_commit(switchyard, commit, tmp_path / "gw")


def test_a_gateway_that_does_not_start_is_reported(tmp_path: Path) -> None:
    broken = Gateway((sys.executable, "-c", "raise SystemExit('broken')"))
    with (
        pytest.raises(RuntimeError, match=r"did not start; see .*gw\.log"),
        running_gateway(broken, {}, tmp_path, "gw"),
    ):
        pass
