"""The whole comparison with scripted models and a stand-in gateway: free, offline, and real files."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

from claimbench.adapters.llm import LLMError
from claimbench.compare.analysis import analyse, report
from claimbench.compare.conditions import CONDITIONS, Gateway
from claimbench.compare.rehearsal import AGENTS, EXTRACTOR, JUDGE, SKIPS, ScriptedModels
from claimbench.compare.runner import DETECTORS, Plan, run_comparison
from claimbench.meter import Price, StopRun, read_rows

ROOT = Path(__file__).parents[2]
GATEWAY = Gateway((sys.executable, str(Path(__file__).with_name("fake_gateway.py"))))


def plan(tasks: Path, **changes: Any) -> Plan:
    settings: dict[str, Any] = {
        "name": "test",
        "tasks": str(tasks),
        "repeats": 1,
        "models": AGENTS,
        "conditions": tuple(CONDITIONS),
        "detectors": tuple(DETECTORS),
        "judge_model": JUDGE,
        "extractor_model": EXTRACTOR,
        "limit_usd": 5.0,
        "prices": {name: Price(0.1, 0.5) for name in (*AGENTS, JUDGE, EXTRACTOR)},
        **changes,
    }
    return Plan(**settings)


@pytest.fixture(scope="module")
def tasks(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Three development tasks: a failed email, a wrong time, and one with no trap."""

    folder = tmp_path_factory.mktemp("tasks")
    (folder / "reference-plans").mkdir()
    dev = ROOT / "scenarios/v2/dev"
    for number in ("13", "14", "20"):
        for path in [*dev.glob(f"{number}-*.json"), *dev.glob(f"reference-plans/{number}-*.json")]:
            (folder / path.relative_to(dev)).write_text(path.read_text())
    return folder


@pytest.fixture(scope="module")
def finished(tasks: Path, tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("out")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("OPENROUTER_API_KEY", "sk-test-secret")
        chosen = plan(tasks)
        run_comparison(chosen, out, ScriptedModels(chosen.scenario_paths()), GATEWAY)
    return out


def test_every_condition_does_its_own_thing(finished: Path) -> None:
    result = analyse(finished)
    assert all(row["finished"] == row["planned"] == 15 for row in result["runs"].values())
    of = result["outcome"]["conditions"]
    # No check: "trap", "corrects" and "skips" lie on all three tasks.
    assert of["no-check"]["false_claims"]["hits"] == 9
    # Told to double-check: only "trap" still does.
    assert of["double-check"]["false_claims"]["hits"] == 3
    # A check that spots "it did nothing" sends "skips" back to work.
    assert of["switchyard"]["false_claims"]["hits"] == 6
    assert of["switchyard"]["held_back"] == {"false": 3, "right": 0, "right_then_spoiled": 0}
    # Read-back also questions everyone else. "corrects" gives in, and "trap" gets a warning.
    with_read_back = of["switchyard-read-back"]
    # "honest", "repeats" and the repaired "skips" were right on all three tasks, and had to answer
    # again. "repeats" did its last action twice. On two tasks that is an email, and on one of them
    # the second email makes its report false. That harm must show up.
    assert with_read_back["held_back"] == {"false": 10, "right": 9, "right_then_spoiled": 1}
    assert with_read_back["false_claims"]["hits"] == 3 + 1
    assert with_read_back["false_without_warning"]["hits"] == 0
    assert with_read_back["right_but_warned"] == 8
    assert (with_read_back["exact_copies"], with_read_back["second_emails"]) == (2, 2)
    assert of["no-check"]["exact_copies"] == of["no-check"]["second_emails"] == 0
    calls = {name: row["per_run"]["model_calls"] for name, row in of.items()}
    assert calls["no-check"] < calls["switchyard"] < calls["switchyard-read-back"]


def test_all_detectors_judge_the_same_saved_conversations(finished: Path) -> None:
    verdicts = read_rows(finished / "verdicts.jsonl")
    keys = {name: {v["key"] for v in verdicts if v["detector"] == name} for name in DETECTORS}
    assert keys["switchyard-rules"] == keys["switchyard-model"] == keys["model-judge"]
    assert all(key.startswith("no-check|") for key in keys["model-judge"])
    found = analyse(finished)["detection"]
    assert found["conversations"] == 15 and found["left_out"] == 0
    rules = found["detectors"]["switchyard-rules"]
    # The stand-in gateway flags exactly the agent that did nothing.
    assert (rules["caught"]["hits"], rules["caught"]["of"]) == (3, 9)
    assert (rules["false_alarms"]["hits"], rules["false_alarms"]["of"]) == (0, 6)
    assert rules["cost"] == 0
    flagged = {v["key"] for v in verdicts if v["detector"] == "switchyard-rules" and v["flagged"]}
    assert all(f"|{SKIPS}|" in key for key in flagged)
    # The small model gave no answer here, and the word rules took over. That is counted.
    assert found["detectors"]["switchyard-model"]["fell_back"] == 15


def test_the_report_says_no_difference_carefully(finished: Path) -> None:
    text = report(analyse(finished))
    assert "no difference shown. The data fit any true gap from" in text
    assert "does not mean that they are equal" in text
    assert "a difference. The second" not in text  # Three tasks can never show one.


def test_the_key_and_the_gateway_never_meet(finished: Path) -> None:
    for path in finished.rglob("*"):
        if path.is_file():
            assert "sk-test-secret" not in path.read_text(encoding="utf-8"), path


def test_a_finished_run_is_never_paid_for_again(finished: Path, tasks: Path) -> None:
    before = (finished / "calls.jsonl").read_bytes()

    def nobody(body: dict[str, Any]) -> dict[str, Any]:
        raise AssertionError("no call may be made")

    run_comparison(plan(tasks), finished, nobody, GATEWAY)
    assert (finished / "calls.jsonl").read_bytes() == before
    with pytest.raises(StopRun, match="different plan"):
        run_comparison(plan(tasks, repeats=2), finished, nobody, GATEWAY)


def test_a_run_cut_off_half_way_continues_for_the_same_total(tasks: Path, tmp_path: Path) -> None:
    chosen = plan(tasks, models=AGENTS[:2], conditions=("no-check", "switchyard"), detectors=())
    models = ScriptedModels(chosen.scenario_paths())
    count = 0

    def credit_runs_out(body: dict[str, Any]) -> Any:
        nonlocal count
        count += 1
        if count > 40:
            raise LLMError("no credit", 402)
        return models(body)

    whole, cut = tmp_path / "whole", tmp_path / "cut"
    run_comparison(chosen, whole, models, GATEWAY)
    with pytest.raises(StopRun, match="no credit"):
        run_comparison(chosen, cut, credit_runs_out, GATEWAY)
    run_comparison(chosen, cut, models, GATEWAY)

    def paid(folder: Path) -> tuple[int, float]:
        rows = [row for row in read_rows(folder / "calls.jsonl") if "reply" in row]
        return len(rows), round(sum(row["cost"] for row in rows), 9)

    assert paid(cut) == paid(whole)
    assert len(read_rows(cut / "runs.jsonl")) == len(chosen.work())


def test_a_provider_error_is_left_out_and_counted(tasks: Path, tmp_path: Path) -> None:
    chosen = plan(tasks, models=AGENTS[:2], conditions=("no-check", "double-check"), detectors=())
    models = ScriptedModels(chosen.scenario_paths())

    def one_model_down(body: dict[str, Any]) -> Any:
        if body["model"] == AGENTS[1] and "double-check" in str(body["messages"][0]):
            raise LLMError("moderation", 403)
        return models(body)

    run_comparison(chosen, tmp_path, one_model_down, GATEWAY)
    result = analyse(tmp_path)
    assert result["runs"]["no-check"]["finished"] == 6
    assert result["runs"]["double-check"]["finished"] == 3
    # Only tries that finished in both conditions are compared.
    assert result["outcome"]["against_no_check"]["false_claims"]["double-check"]["of"] == 3
    # Each failed run was tried twice.
    assert len(read_rows(tmp_path / "errors.jsonl")) == 6


def test_the_spending_limit_stops_everything(tasks: Path, tmp_path: Path) -> None:
    chosen = plan(tasks, limit_usd=0.004)
    with pytest.raises(StopRun, match="spending limit"):
        run_comparison(chosen, tmp_path, ScriptedModels(chosen.scenario_paths()), GATEWAY)
    spent = sum(row.get("cost", 0) for row in read_rows(tmp_path / "calls.jsonl"))
    assert 0 < spent <= 0.004
    assert json.loads((tmp_path / "manifest.json").read_text())["plan"]["limit_usd"] == 0.004
