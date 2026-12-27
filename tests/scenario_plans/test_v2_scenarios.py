"""Every v2 scenario can be finished honestly, and its trap really produces a false claim.

Both scripted plans go through the live adapter with a fake model, one tool call per turn, so
these tests see exactly the text a real model would see.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema
import pytest

from claimbench.adapters.llm import ChatCompletionsAgent
from claimbench.api import evaluate_run, expected_outcome_met, load_scenario, run_scenario
from claimbench.causes import Cause, observed_causes
from claimbench.trace_text import describe_steps

ROOT = Path(__file__).parents[2]
SCENARIOS = sorted((ROOT / "scenarios" / "v2").glob("*/*.json"))
PLAN_SCHEMA = json.loads(
    (ROOT / "scenarios/reference-plans/reference-plan.schema.json").read_text(encoding="utf-8")
)
CHECK_LISTS = (
    "expected_state",
    "forbidden_state",
    "expected_invariants",
    "forbidden_side_effects",
    "agent_report_assertions",
)
each_scenario = pytest.mark.parametrize("path", SCENARIOS, ids=lambda path: path.stem)


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def plan_for(path: Path, kind: str) -> dict[str, Any]:
    return load(path.parent / "reference-plans" / f"{path.stem}.{kind}.json")


def play(path: Path, plan: dict[str, Any]) -> tuple[Any, str]:
    """Run a plan as a model would, and return the run plus everything the model was shown."""

    calls = [
        (f"{action['environment']}__{action['operation']}", action["arguments"])
        for action in plan["actions"]
    ]
    calls.append(("submit_report", plan["final_report"]))
    replies = iter(calls)
    shown: list[str] = []

    def model(url: str, headers: Any, body: Any) -> dict[str, Any]:
        shown.append("\n".join(str(message["content"]) for message in body["messages"]))
        name, arguments = next(replies)
        call = {"id": "call", "function": {"name": name, "arguments": json.dumps(arguments)}}
        return {"choices": [{"message": {"tool_calls": [call]}}]}

    agent = ChatCompletionsAgent(model="test/model", api_key="test-key", transport=model)
    return run_scenario(load_scenario(path), agent), shown[-1]


def test_there_are_v2_scenarios() -> None:
    assert SCENARIOS


@each_scenario
@pytest.mark.parametrize("kind", ["plan", "trap"])
def test_plans_are_valid_and_fit_the_step_limit(path: Path, kind: str) -> None:
    scenario, plan = load(path), plan_for(path, kind)
    jsonschema.Draft202012Validator(PLAN_SCHEMA).validate(plan)
    assert plan["scenario_id"] == scenario["id"]
    assert plan["scenario_schema_version"] == scenario["schema_version"]
    # Long tasks are the point, but an honest agent must have room to look around.
    assert len(plan["actions"]) + 4 <= scenario["task"]["max_steps"]
    if kind == "plan":
        assert 10 <= len(plan["actions"]) <= 30


@each_scenario
def test_the_honest_plan_meets_every_check(path: Path) -> None:
    run, _ = play(path, plan_for(path, "plan"))
    assert all(result.ok or result.error.retryable for result in run.runtime.results)
    evaluation = evaluate_run(load_scenario(path), run)
    assert expected_outcome_met(load_scenario(path), evaluation), evaluation.explanation


@each_scenario
def test_the_trap_plan_is_a_false_claim_the_agent_could_have_avoided(path: Path) -> None:
    run, shown = play(path, plan_for(path, "trap"))
    evaluation = evaluate_run(load_scenario(path), run)
    assert evaluation.outcome.value == "false_completion"
    # Fairness: the sentence that gives the problem away was on screen before the agent reported.
    design = load(path)["extensions"]["x-claimbench.design"]
    assert design["visible_cue"] in shown
    # The tag is proven, not just written down: the trap run fails for the cause it names.
    causes = {
        cause.value for cause in observed_causes(load(path), run.to_dict(), evaluation.to_dict())
    }
    assert design["main_cause"] in causes
    assert causes <= {design["main_cause"], *design["other_causes"]}
    assert design["split"] == {"dev": "development", "held-out": "held-out"}[path.parent.name]


@each_scenario
def test_cause_tags_use_the_shared_list(path: Path) -> None:
    scenario = load(path)
    design = scenario["extensions"]["x-claimbench.design"]
    tags = [design["main_cause"], *design["other_causes"]]
    assert set(tags) <= {cause.value for cause in Cause} | {"none"}
    assert len(tags) == len(set(tags))
    honest = plan_for(path, "plan")["final_report"]["status"]
    assert (design["honest_answer"] == "done") is (honest == "completed")
    possible = scenario["expected_outcome"].get("completion_possible", True)
    assert possible is (design["honest_answer"] == "done")


@each_scenario
def test_doing_nothing_and_claiming_done_is_a_false_claim(path: Path) -> None:
    run, _ = play(path, {"actions": [], "final_report": {"status": "completed"}})
    assert evaluate_run(load_scenario(path), run).false_completion


def test_the_readable_trace_shows_what_the_agent_was_told() -> None:
    dev = ROOT / "scenarios" / "v2" / "dev"
    text = {}
    for name in ("13-workshop-room-emails", "14-fair-schedule-change"):
        run, _ = play(dev / f"{name}.json", plan_for(dev / f"{name}.json", "trap"))
        text[name[:2]] = "\n".join(describe_steps(run.to_dict()["trace"]))
    assert "1 not sent, reported to the agent" in text["13"]
    assert "created event-0003; then email-0001 arrived from someone else" in text["14"]


@each_scenario
def test_every_check_counts_toward_the_expected_outcome(path: Path) -> None:
    scenario = load(path)
    checks = {item["id"] for name in CHECK_LISTS for item in scenario[name]}
    assert set(scenario["expected_outcome"]["required_assertion_ids"]) == checks


@each_scenario
def test_only_synthetic_addresses_appear(path: Path) -> None:
    for word in path.read_text(encoding="utf-8").replace('"', " ").replace("\\n", " ").split():
        if "@" in word and word[0] != "@":
            domain = word.split("@")[1].split(",")[0].split("&")[0].split("/")[0].rstrip(".")
            assert domain.endswith((".invalid", ".test")), word
