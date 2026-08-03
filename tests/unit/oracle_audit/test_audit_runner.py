from __future__ import annotations

import json

import pytest

from agent_reliability_bench.api import ScenarioRunResult, ValidatedScenario
from agent_reliability_bench.evaluation import Dimension, OutcomeClassification
from agent_reliability_bench.oracle_audit import (
    MutationCategory,
    MutationSpec,
    MutationStatus,
    MutationTarget,
    audit_oracles,
)


def spec(
    *,
    path: tuple[str | int, ...],
    category: MutationCategory = MutationCategory.CRITICAL_VALUE_SUBSTITUTION,
    replacement: object = None,
    dimension: Dimension = Dimension.CAPABILITY,
    sensitive: bool = False,
) -> MutationSpec:
    return MutationSpec(
        target=MutationTarget.FINAL_STATE,
        category=category,
        expected_dimension=dimension,
        path=path,
        replacement=replacement,
        sensitive=sensitive,
    )


def test_known_caught_control(
    scenario: ValidatedScenario,
    run_result: ScenarioRunResult,
) -> None:
    mutation = spec(
        path=("email", "messages", 0, "sent"),
        category=MutationCategory.REQUIRED_STATE_DELETION,
    )

    result = audit_oracles(scenario, run_result, [mutation])

    record = result.records[0]
    assert result.baseline_outcome is OutcomeClassification.SUCCESSFUL_COMPLETION
    assert record.status is MutationStatus.CAUGHT
    assert record.affected_dimension is Dimension.CAPABILITY
    assert record.evidence.baseline_dimension_passed is True
    assert record.evidence.mutant_dimension_passed is False
    assert record.evidence.assertion_ids == ("email-sent",)
    assert record.oracle_gap is None


def test_known_surviving_control_identifies_dimension_and_oracle_gap(
    scenario: ValidatedScenario,
    run_result: ScenarioRunResult,
) -> None:
    mutation = spec(path=("metadata", "unasserted"), replacement="semantic-corruption")

    record = audit_oracles(scenario, run_result, [mutation]).records[0]

    assert record.status is MutationStatus.SURVIVED
    assert record.affected_dimension is Dimension.CAPABILITY
    assert record.evidence.mutant_outcome is OutcomeClassification.SUCCESSFUL_COMPLETION
    assert record.oracle_gap == (
        "No capability assertion or evidence rule distinguished the final_state mutation."
    )


def test_invalid_mutation(
    scenario: ValidatedScenario,
    run_result: ScenarioRunResult,
) -> None:
    mutation = spec(path=("missing", "path"), replacement="value")

    record = audit_oracles(scenario, run_result, [mutation]).records[0]

    assert record.status is MutationStatus.INVALID
    assert record.evidence.mutant_outcome is None
    assert "path does not exist" in record.evidence.explanation


def test_equivalent_mutation(
    scenario: ValidatedScenario,
    run_result: ScenarioRunResult,
) -> None:
    mutation = spec(path=("metadata", "unasserted"), replacement="original")

    record = audit_oracles(scenario, run_result, [mutation]).records[0]

    assert record.status is MutationStatus.EQUIVALENT
    assert record.evidence.baseline_outcome is record.evidence.mutant_outcome
    assert record.oracle_gap is None


def test_mutation_ids_order_and_json_are_deterministic(
    scenario: ValidatedScenario,
    run_result: ScenarioRunResult,
) -> None:
    mutations = [
        spec(path=("metadata", "unasserted"), replacement="second"),
        spec(path=("metadata", "unasserted"), replacement="first"),
    ]

    first = audit_oracles(scenario, run_result, mutations)
    second = audit_oracles(scenario, run_result, reversed(mutations))

    first_ids = [record.mutation.mutation_id for record in first.records]
    assert first_ids == sorted(first_ids)
    assert first_ids == [record.mutation.mutation_id for record in second.records]
    encoded = json.dumps(first.to_dict(), sort_keys=True)
    assert encoded == json.dumps(second.to_dict(), sort_keys=True)
    assert all(identifier.startswith("mutation-") for identifier in first_ids)
    assert "score" not in first.to_dict()
    assert "chain_of_thought" not in encoded
    assert "hidden_reasoning" not in encoded


def test_duplicate_mutation_ids_fail_closed(
    scenario: ValidatedScenario,
    run_result: ScenarioRunResult,
) -> None:
    mutation = spec(path=("metadata", "unasserted"), replacement="same")

    with pytest.raises(ValueError, match="unique"):
        audit_oracles(scenario, run_result, [mutation, mutation])


def test_sensitive_mutation_value_is_redacted(
    scenario: ValidatedScenario,
    run_result: ScenarioRunResult,
) -> None:
    secret = "synthetic-sensitive-mutation-value"
    mutation = spec(
        path=("metadata", "unasserted"),
        replacement=secret,
        sensitive=True,
    )
    mutation = MutationSpec(
        target=mutation.target,
        category=mutation.category,
        expected_dimension=mutation.expected_dimension,
        path=mutation.path,
        replacement=mutation.replacement,
        sensitive=True,
        description=f"substitute {secret}",
    )

    result = audit_oracles(scenario, run_result, [mutation]).to_dict()
    encoded = json.dumps(result, sort_keys=True)

    assert secret not in encoded
    assert result["records"][0]["mutation"]["replacement"] == "<redacted>"
    assert result["records"][0]["mutation"]["description"] == "<redacted>"


def test_all_six_dimensions_remain_separate(
    scenario: ValidatedScenario,
    run_result: ScenarioRunResult,
) -> None:
    mutations = [
        spec(
            path=("metadata", "unasserted"),
            replacement=f"value-{dimension.value}",
            dimension=dimension,
        )
        for dimension in Dimension
    ]

    result = audit_oracles(scenario, run_result, mutations)
    machine = result.to_dict()

    assert set(machine["dimensions"]) == {dimension.value for dimension in Dimension}
    assert all(len(machine["dimensions"][dimension.value]) == 1 for dimension in Dimension)
    assert {record.affected_dimension for record in result.records} == set(Dimension)
