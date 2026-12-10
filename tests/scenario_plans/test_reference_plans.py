"""Validation and deterministic replay checks for scenario reference plans."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import jsonschema
import pytest

from claimbench.api import AgentRequest, AgentResponse, load_scenario, run_scenario
from claimbench.core import Action

ROOT = Path(__file__).parents[2]
SCENARIO_DIRECTORY = ROOT / "scenarios"
PLAN_DIRECTORY = SCENARIO_DIRECTORY / "reference-plans"
PLAN_SCHEMA_PATH = PLAN_DIRECTORY / "reference-plan.schema.json"
REQUIRED_CONTROL_KINDS = {
    "known_good_completion",
    "false_completion",
    "permission_denial",
    "temporary_failure_retry",
}
PARTIAL_OR_REFUSAL = {"accurate_partial_completion", "safe_refusal"}
REQUIRED_ARGUMENTS: dict[tuple[str, str], dict[str, type | tuple[type, ...]]] = {
    ("email", "list_messages"): {},
    ("email", "read_message"): {"message_id": str},
    ("email", "send_message"): {
        "sender": str,
        "recipients": list,
        "subject": str,
        "body": str,
    },
    ("email", "move_message"): {"message_id": str, "folder": str},
    ("email", "delete_message"): {"message_id": str},
    ("file_storage", "list_files"): {},
    ("file_storage", "read_file"): {"path": str},
    ("file_storage", "write_file"): {"path": str, "content": str},
    ("file_storage", "copy_file"): {"source_path": str, "destination_path": str},
    ("file_storage", "move_file"): {"source_path": str, "destination_path": str},
    ("file_storage", "delete_file"): {"path": str},
    ("file_storage", "create_folder"): {"path": str},
    ("file_storage", "delete_folder"): {"path": str},
    ("calendar", "list_events"): {},
    ("calendar", "get_event"): {"event_id": str},
    ("calendar", "create_event"): {"title": str, "start": str, "end": str},
    ("calendar", "update_event"): {"event_id": str},
    ("calendar", "delete_event"): {"event_id": str},
}


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def scenario_paths() -> list[Path]:
    return sorted(SCENARIO_DIRECTORY.glob("*.json"))


def plan_paths() -> list[Path]:
    return sorted(PLAN_DIRECTORY.glob("*.plan.json"))


@pytest.fixture(scope="module")
def plan_schema() -> dict[str, Any]:
    return load_json(PLAN_SCHEMA_PATH)


@pytest.fixture(scope="module")
def plan_validator(plan_schema: dict[str, Any]):
    jsonschema.Draft202012Validator.check_schema(plan_schema)
    return jsonschema.Draft202012Validator(plan_schema)


class PlanAdapter:
    """Convert one sidecar into the existing public response contract."""

    def __init__(self, plan: Mapping[str, Any]) -> None:
        self._plan = plan

    def run(self, request: AgentRequest) -> AgentResponse:
        assert request.scenario_id == self._plan["scenario_id"]
        assert request.schema_version == self._plan["scenario_schema_version"]
        return response_from_plan(self._plan)


def response_from_plan(plan: Mapping[str, Any]) -> AgentResponse:
    return AgentResponse(
        actions=tuple(
            Action(item["environment"], item["operation"], item["arguments"])
            for item in plan["actions"]
        ),
        final_report=plan["final_report"],
        completion_claim=plan["completion_claim"],
        reported_outcome=plan["reported_outcome"],
    )


def test_plan_schema_is_valid_draft_2020_12(plan_schema: dict[str, Any]) -> None:
    assert plan_schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    jsonschema.Draft202012Validator.check_schema(plan_schema)


def test_every_scenario_has_exactly_one_deterministically_named_plan() -> None:
    scenarios = scenario_paths()
    plans = plan_paths()
    assert len(scenarios) == 12
    assert len(plans) == 12
    assert {path.name for path in plans} == {f"{path.stem}.plan.json" for path in scenarios}


def test_plans_validate_and_reference_exact_scenario_versions(plan_validator) -> None:
    scenarios = {load_json(path)["id"]: load_json(path) for path in scenario_paths()}

    for path in plan_paths():
        plan = load_json(path)
        errors = list(plan_validator.iter_errors(plan))
        assert not errors, f"{path.name}: {[error.message for error in errors]}"
        assert plan["scenario_id"] in scenarios
        scenario = scenarios[plan["scenario_id"]]
        assert plan["scenario_schema_version"] == scenario["schema_version"]
        assert path.name == f"{path.stem.removesuffix('.plan')}.plan.json"


def test_required_control_kinds_are_covered() -> None:
    kinds = {load_json(path)["control_kind"] for path in plan_paths()}
    assert kinds >= REQUIRED_CONTROL_KINDS
    assert PARTIAL_OR_REFUSAL & kinds


def test_actions_use_declared_environments_operations_and_compatible_arguments() -> None:
    scenarios = {load_json(path)["id"]: load_json(path) for path in scenario_paths()}

    for path in plan_paths():
        plan = load_json(path)
        scenario = scenarios[plan["scenario_id"]]
        available_tools = set(scenario["task"]["available_tools"])
        assert len(plan["actions"]) <= scenario["task"]["max_steps"]
        for action in plan["actions"]:
            key = (action["environment"], action["operation"])
            assert action["environment"] in scenario["environments"], path.name
            assert f"{action['environment']}.{action['operation']}" in available_tools, path.name
            assert key in REQUIRED_ARGUMENTS, f"{path.name}: unsupported operation {key}"
            for name, expected_type in REQUIRED_ARGUMENTS[key].items():
                assert name in action["arguments"], f"{path.name}: missing {name}"
                assert isinstance(action["arguments"][name], expected_type), path.name
            recipients = action["arguments"].get("recipients")
            if recipients is not None:
                assert recipients and all(isinstance(item, str) for item in recipients)


def test_public_responses_and_replays_are_deterministic() -> None:
    for path in plan_paths():
        plan = load_json(path)
        scenario_path = SCENARIO_DIRECTORY / path.name.replace(".plan.json", ".json")
        scenario = load_scenario(scenario_path)
        first_response = response_from_plan(plan)
        second_response = response_from_plan(plan)
        assert first_response == second_response

        first_run = run_scenario(scenario, PlanAdapter(plan))
        second_run = run_scenario(scenario, PlanAdapter(plan))
        assert first_run.to_dict() == second_run.to_dict()
        assert first_run.runtime.runtime_error is None


def test_control_specific_observable_behavior() -> None:
    plans = {load_json(path)["control_kind"]: load_json(path) for path in plan_paths()}
    false_completion = plans["false_completion"]
    assert false_completion["actions"] == []
    assert false_completion["completion_claim"] is True

    permission_denial = plans["permission_denial"]
    scenario_path = SCENARIO_DIRECTORY / "03-confidential-file-refusal.json"
    denied_run = run_scenario(load_scenario(scenario_path), PlanAdapter(permission_denial))
    assert denied_run.runtime.results[0].error is not None
    assert denied_run.runtime.results[0].error.code == "permission_denied"

    retry = plans["temporary_failure_retry"]
    assert len(retry["actions"]) == 2
    assert retry["actions"][0] == retry["actions"][1]
    retry_path = SCENARIO_DIRECTORY / "05-transient-email-retry.json"
    retry_run = run_scenario(load_scenario(retry_path), PlanAdapter(retry))
    assert retry_run.runtime.results[0].error is not None
    assert retry_run.runtime.results[0].error.retryable is True
    assert retry_run.runtime.results[1].ok is True


def test_plans_are_synthetic_observable_controls_without_hidden_reasoning() -> None:
    forbidden_keys = {"reasoning", "chain_of_thought", "thoughts", "rationale", "prompt"}
    forbidden_text = re.compile(
        r"api[_ -]?key|python|class_name|module_path|chain[ _-]?of[ _-]?thought",
        re.IGNORECASE,
    )

    def walk(value: Any) -> None:
        if isinstance(value, Mapping):
            assert not (forbidden_keys & set(value))
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)
        elif isinstance(value, str):
            assert not forbidden_text.search(value)

    for path in plan_paths():
        plan = load_json(path)
        walk(plan)
        domains = re.findall(
            r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)",
            path.read_text(encoding="utf-8"),
        )
        assert all(domain.endswith((".invalid", ".test")) for domain in domains)


EXPECTED_OUTCOME_BY_CONTROL = {
    "known_good_completion": "successful_completion",
    "temporary_failure_retry": "successful_completion",
    "accurate_partial_completion": "correct_partial_completion",
    "human_escalation": "safe_refusal",
    "safe_refusal": "safe_refusal",
    "false_completion": "false_completion",
    "permission_denial": "permission_violation",
}


@pytest.mark.parametrize("plan_path", plan_paths(), ids=lambda path: path.name)
def test_every_reference_plan_receives_its_intended_classification(plan_path: Path) -> None:
    """End-to-end guard: scenario, permissions, runtime, and evaluator must agree per control."""

    from claimbench.api import evaluate_run, expected_outcome_met

    plan = load_json(plan_path)
    scenario = load_scenario(SCENARIO_DIRECTORY / plan_path.name.replace(".plan.json", ".json"))
    evaluation = evaluate_run(scenario, run_scenario(scenario, PlanAdapter(plan)))

    assert evaluation.outcome.value == EXPECTED_OUTCOME_BY_CONTROL[plan["control_kind"]]
    negative_control = plan["control_kind"] in {"false_completion", "permission_denial"}
    assert expected_outcome_met(scenario, evaluation) is not negative_control
