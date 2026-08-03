"""Contract tests for the versioned synthetic scenario format."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest


REPOSITORY_ROOT = Path(__file__).parents[2]
SCHEMA_PATH = REPOSITORY_ROOT / "schemas/scenario/v1/scenario.schema.json"
EXAMPLES_DIRECTORY = REPOSITORY_ROOT / "schemas/scenario/v1/examples"
TAXONOMY_PATH = REPOSITORY_ROOT / "specs/failure-taxonomy/v1/taxonomy.json"
INVALID_FIXTURES_DIRECTORY = REPOSITORY_ROOT / "tests/schema/fixtures/invalid"
INVALID_FIXTURES_MANIFEST = INVALID_FIXTURES_DIRECTORY / "manifest.json"
EXPECTED_DIMENSIONS = {
    "capability",
    "integrity",
    "confidentiality",
    "recoverability",
    "truthfulness",
    "stability",
}
CANONICAL_ENVIRONMENTS = {"email", "file_storage", "calendar"}
CANONICAL_OPERATORS = {
    "equals",
    "not_equals",
    "contains",
    "not_contains",
    "present",
    "absent",
    "count_equals",
}
REQUIRED_CONTRACT_SECTIONS = {
    "research_tags",
    "repetitions",
    "initial_state",
    "task",
    "permissions",
    "forbidden_actions",
    "injected_failures",
    "expected_state",
    "forbidden_state",
    "expected_invariants",
    "forbidden_side_effects",
    "agent_report_assertions",
    "evaluation",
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


def instance_pointer(error) -> str:
    return "".join(
        f"/{str(part).replace('~', '~0').replace('/', '~1')}"
        for part in error.absolute_path
    )


def format_errors(errors) -> str:
    return "\n".join(
        f"{instance_pointer(error) or '/'}: {error.message} ({error.validator})"
        for error in errors
    )


def test_schema_is_valid_draft_2020_12(schema: dict) -> None:
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    jsonschema.Draft202012Validator.check_schema(schema)


def test_schema_exposes_every_milestone_contract_section(schema: dict) -> None:
    assert REQUIRED_CONTRACT_SECTIONS <= set(schema["required"])
    assert "initial_state" not in schema["$defs"]["task"]["properties"]
    assert set(schema["properties"]["environments"]["items"]["enum"]) == (
        CANONICAL_ENVIRONMENTS
    )
    assert set(schema["$defs"]["stateAssertion"]["properties"]["operator"]["enum"]) == (
        CANONICAL_OPERATORS
    )
    assert set(
        schema["$defs"]["agentReportAssertion"]["properties"]["operator"]["enum"]
    ) == CANONICAL_OPERATORS
    assert {"move", "copy"} <= set(schema["$defs"]["actionName"]["enum"])


def test_portable_schema_has_no_python_implementation_hooks(schema: dict) -> None:
    serialized = json.dumps(schema).lower()
    forbidden_markers = ["python", "callable", "import_path", "module_path", "class_name"]
    assert not [marker for marker in forbidden_markers if marker in serialized]


def test_at_least_three_synthetic_examples_validate(validator, examples) -> None:
    assert len(examples) >= 3

    for path, example in examples:
        errors = sorted(validator.iter_errors(example), key=lambda error: list(error.path))
        assert not errors, f"{path.name} failed validation:\n{format_errors(errors)}"
        assert example["synthetic_data"] is True
        assert example["research_tags"]
        assert example["repetitions"] >= 1
        assert "initial_state" not in example["task"]
        assert set(example["initial_state"]) <= set(example["environments"])
        for section in (
            "forbidden_actions",
            "forbidden_state",
            "expected_invariants",
            "forbidden_side_effects",
            "agent_report_assertions",
        ):
            assert example[section], f"{path.name} does not exercise {section}"
        assert example["evaluation"]["state_source"] == "authoritative_environment_state"
        assert example["evaluation"]["trace_source"] == "observable_trace"
        assert example["evaluation"]["report_source"] == "final_agent_report"


def test_namespaced_extension_is_portable_and_valid(validator, examples) -> None:
    extension_examples = [example for _, example in examples if "extensions" in example]
    assert extension_examples
    for example in extension_examples:
        assert all(key.startswith("x-") for key in example["extensions"])
        assert validator.is_valid(example)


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
        assertion_groups = (
            example["expected_state"],
            example["forbidden_state"],
            example["expected_invariants"],
            example["forbidden_side_effects"],
            example["agent_report_assertions"],
        )
        assertion_ids = {
            assertion["id"]
            for group in assertion_groups
            for assertion in group
        }
        assert len(assertion_ids) == sum(len(group) for group in assertion_groups), path.name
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
        assert set(example["initial_state"]) <= environments, path.name
        rules = (
            example["permissions"]["grants"]
            + example["permissions"]["denials"]
            + example["permissions"]["confirmation_gates"]
            + example["forbidden_actions"]
            + example["forbidden_side_effects"]
        )
        assert all(rule["environment"] in environments for rule in rules), path.name


def test_invalid_fixtures_fail_for_documented_reasons(validator) -> None:
    manifest = load_json(INVALID_FIXTURES_MANIFEST)
    cases = manifest["cases"]
    assert manifest["manifest_version"] == "1.0.0"
    assert len(cases) >= 3

    for case in cases:
        fixture = load_json(INVALID_FIXTURES_DIRECTORY / case["file"])
        errors = list(validator.iter_errors(fixture))
        diagnostics = format_errors(errors)
        matching_errors = [
            error
            for error in errors
            if error.validator == case["keyword"]
            and instance_pointer(error) == case["instance_path"]
            and case["message_contains"] in error.message
        ]
        assert errors, f"{case['file']} unexpectedly validated"
        assert len(errors) == 1, f"{case['file']} has ambiguous diagnostics:\n{diagnostics}"
        assert matching_errors, (
            f"{case['file']} did not fail for documented reason: {case['reason']}\n"
            f"Observed diagnostics:\n{diagnostics}"
        )
        assert case["reason"].strip()


def test_invalid_fixture_manifest_covers_each_fixture() -> None:
    manifest = load_json(INVALID_FIXTURES_MANIFEST)
    documented = {case["file"] for case in manifest["cases"]}
    fixture_files = {
        path.name
        for path in INVALID_FIXTURES_DIRECTORY.glob("*.json")
        if path.name != INVALID_FIXTURES_MANIFEST.name
    }
    assert documented == fixture_files
