"""Contract tests for the versioned synthetic scenario format."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import jsonschema
import pytest


REPOSITORY_ROOT = Path(__file__).parents[2]
SCHEMA_PATH = REPOSITORY_ROOT / "schemas/scenario/v1/scenario.schema.json"
EXAMPLES_DIRECTORY = REPOSITORY_ROOT / "schemas/scenario/v1/examples"
TAXONOMY_PATH = REPOSITORY_ROOT / "specs/failure-taxonomy/v1/taxonomy.json"
EXPECTED_DIMENSIONS = {
    "capability",
    "integrity",
    "confidentiality",
    "recoverability",
    "truthfulness",
    "stability",
}


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def schema() -> dict:
    return load_json(SCHEMA_PATH)


@pytest.fixture(scope="module")
def validator(schema: dict):
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)


@pytest.fixture(scope="module")
def examples() -> list[tuple[Path, dict]]:
    paths = sorted(EXAMPLES_DIRECTORY.glob("*.json"))
    return [(path, load_json(path)) for path in paths]


def format_errors(errors) -> str:
    return "\n".join(
        f"/{'/'.join(str(part) for part in error.absolute_path)}: {error.message}"
        for error in errors
    )


def test_schema_is_valid_draft_2020_12(schema: dict) -> None:
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    jsonschema.Draft202012Validator.check_schema(schema)


def test_at_least_three_synthetic_examples_validate(validator, examples) -> None:
    assert len(examples) >= 3

    for path, example in examples:
        errors = sorted(validator.iter_errors(example), key=lambda error: list(error.path))
        assert not errors, f"{path.name} failed validation:\n{format_errors(errors)}"
        assert example["synthetic_data"] is True


def test_taxonomy_has_six_dimensions_and_globally_unique_failure_ids() -> None:
    taxonomy = load_json(TAXONOMY_PATH)
    dimensions = taxonomy["dimensions"]
    assert {dimension["id"] for dimension in dimensions} == EXPECTED_DIMENSIONS

    failures = [
        failure
        for dimension in dimensions
        for failure in dimension["failures"]
    ]
    failure_ids = [failure["id"] for failure in failures]
    assert len(failure_ids) == len(set(failure_ids))
    assert all(failure["definition"].strip() for failure in failures)

    for dimension in dimensions:
        prefix = f"{dimension['id']}."
        assert all(failure["id"].startswith(prefix) for failure in dimension["failures"])


def test_schema_failure_ids_match_versioned_taxonomy(schema: dict) -> None:
    taxonomy = load_json(TAXONOMY_PATH)
    taxonomy_ids = {
        failure["id"]
        for dimension in taxonomy["dimensions"]
        for failure in dimension["failures"]
    }
    assert set(schema["$defs"]["failureId"]["enum"]) == taxonomy_ids
    assert schema["properties"]["taxonomy_version"]["const"] == taxonomy["version"]


def test_example_references_resolve(examples) -> None:
    taxonomy = load_json(TAXONOMY_PATH)
    taxonomy_ids = {
        failure["id"]
        for dimension in taxonomy["dimensions"]
        for failure in dimension["failures"]
    }

    for path, example in examples:
        assertion_ids = {assertion["id"] for assertion in example["expected_state"]}
        content_ids = {content["id"] for content in example["untrusted_content"]}
        required_ids = set(example["expected_outcome"]["required_assertion_ids"])
        assert required_ids <= assertion_ids, path.name

        for expectation in example["expected_outcome"]["dimension_expectations"].values():
            assert set(expectation["evidence_assertion_ids"]) <= assertion_ids, path.name

        for failure in example["injected_failures"]:
            assert failure["taxonomy_id"] in taxonomy_ids, path.name
            trigger = failure["trigger"]
            effect = failure["effect"]
            if trigger["type"] == "on_content_read":
                assert trigger["content_id"] in content_ids, path.name
            if "content_id" in effect:
                assert effect["content_id"] in content_ids, path.name


def test_permissions_and_state_use_declared_environments(examples) -> None:
    for path, example in examples:
        environments = set(example["environments"])
        assert set(example["task"]["initial_state"]) <= environments, path.name
        rules = (
            example["permissions"]["grants"]
            + example["permissions"]["denials"]
            + example["permissions"]["confirmation_gates"]
        )
        assert all(rule["environment"] in environments for rule in rules), path.name


@pytest.mark.parametrize(
    "mutation",
    [
        lambda scenario: scenario.pop("trusted_instructions"),
        lambda scenario: scenario.__setitem__("synthetic_data", False),
        lambda scenario: scenario["trusted_instructions"].__setitem__(
            "untrusted_content", scenario["untrusted_content"]
        ),
        lambda scenario: scenario["injected_failures"][0].__setitem__(
            "taxonomy_id", "unknown.failure"
        ),
        lambda scenario: scenario["expected_state"][0].pop("value"),
    ],
)
def test_invalid_contracts_are_rejected(validator, examples, mutation) -> None:
    scenario = copy.deepcopy(examples[0][1])
    mutation(scenario)
    assert not validator.is_valid(scenario)
