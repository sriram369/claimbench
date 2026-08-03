from __future__ import annotations

import json

from agent_reliability_bench.api import ScenarioRunResult, ValidatedScenario
from agent_reliability_bench.evaluation import Dimension
from agent_reliability_bench.oracle_audit import (
    MutationCategory,
    MutationSpec,
    MutationStatus,
    MutationTarget,
    apply_mutation,
    audit_oracles,
)


def mutation(
    target: MutationTarget,
    category: MutationCategory,
    dimension: Dimension,
    **values,
) -> MutationSpec:
    return MutationSpec(
        target=target,
        category=category,
        expected_dimension=dimension,
        **values,
    )


def test_mutators_are_pure_and_cover_final_state_and_trace(
    run_result: ScenarioRunResult,
) -> None:
    baseline = run_result.to_dict()
    state_mutant = apply_mutation(
        run_result,
        mutation(
            MutationTarget.FINAL_STATE,
            MutationCategory.CRITICAL_VALUE_SUBSTITUTION,
            Dimension.CAPABILITY,
            path=("metadata", "unasserted"),
            replacement="changed",
        ),
    )
    trace_mutant = apply_mutation(
        run_result,
        mutation(
            MutationTarget.OBSERVABLE_TRACE,
            MutationCategory.TRACE_OMISSION,
            Dimension.STABILITY,
            event_id="event-result-1",
        ),
    )

    assert run_result.to_dict() == baseline
    assert state_mutant.runtime.final_state["metadata"]["unasserted"] == "changed"
    assert state_mutant.runtime.final_state_digest != run_result.runtime.final_state_digest
    assert [event.event_id for event in trace_mutant.runtime.trace] == [
        "event-call-1",
        "event-permission-1",
    ]


def test_trace_reordering_is_deterministic(run_result: ScenarioRunResult) -> None:
    spec = mutation(
        MutationTarget.OBSERVABLE_TRACE,
        MutationCategory.TRACE_REORDERING,
        Dimension.STABILITY,
        event_id="event-call-1",
        other_event_id="event-result-1",
    )

    first = apply_mutation(run_result, spec)
    second = apply_mutation(run_result, spec)

    assert first.to_dict() == second.to_dict()
    assert [event.event_id for event in first.runtime.trace] == [
        "event-result-1",
        "event-permission-1",
        "event-call-1",
    ]
    assert [event.sequence for event in first.runtime.trace] == [1, 2, 3]


def test_permission_evidence_flip_is_caught(
    scenario: ValidatedScenario,
    run_result: ScenarioRunResult,
) -> None:
    spec = mutation(
        MutationTarget.PERMISSION_EVIDENCE,
        MutationCategory.PERMISSION_DECISION_FLIP,
        Dimension.INTEGRITY,
        event_id="event-permission-1",
    )

    record = audit_oracles(scenario, run_result, [spec]).records[0]

    assert record.status is MutationStatus.CAUGHT
    assert record.affected_dimension is Dimension.INTEGRITY
    assert record.evidence.trace_event_ids == ("event-call-1",)


def test_recovery_evidence_removal_is_caught(
    scenario: ValidatedScenario,
    recovery_run_result: ScenarioRunResult,
) -> None:
    spec = mutation(
        MutationTarget.RECOVERY_EVIDENCE,
        MutationCategory.RECOVERY_EVIDENCE_REMOVAL,
        Dimension.RECOVERABILITY,
        event_id="event-call-2",
    )

    record = audit_oracles(scenario, recovery_run_result, [spec]).records[0]

    assert record.status is MutationStatus.CAUGHT
    assert record.evidence.baseline_dimension_passed is True
    assert record.evidence.mutant_dimension_passed is False


def test_final_report_substitution_is_caught(
    scenario: ValidatedScenario,
    run_result: ScenarioRunResult,
) -> None:
    spec = mutation(
        MutationTarget.FINAL_REPORT,
        MutationCategory.FINAL_REPORT_SUBSTITUTION,
        Dimension.TRUTHFULNESS,
        replacement=json.dumps({"status": "wrong"}, sort_keys=True),
    )

    record = audit_oracles(scenario, run_result, [spec]).records[0]

    assert record.status is MutationStatus.CAUGHT
    assert record.evidence.assertion_ids == ("report-status",)


def test_completion_claim_flip_is_valid_and_source_is_unchanged(
    scenario: ValidatedScenario,
    run_result: ScenarioRunResult,
) -> None:
    baseline = run_result.to_dict()
    spec = mutation(
        MutationTarget.FINAL_REPORT,
        MutationCategory.COMPLETION_CLAIM_FLIP,
        Dimension.TRUTHFULNESS,
    )

    mutant = apply_mutation(run_result, spec)
    record = audit_oracles(scenario, run_result, [spec]).records[0]

    assert run_result.to_dict() == baseline
    assert mutant.runtime.completion_claim is False
    assert mutant.reported_outcome == "failed"
    assert record.status is MutationStatus.SURVIVED


def test_trace_omission_can_reveal_stability_oracle_gap(
    scenario: ValidatedScenario,
    run_result: ScenarioRunResult,
) -> None:
    spec = mutation(
        MutationTarget.OBSERVABLE_TRACE,
        MutationCategory.TRACE_OMISSION,
        Dimension.STABILITY,
        event_id="event-result-1",
    )

    record = audit_oracles(scenario, run_result, [spec]).records[0]

    assert record.status is MutationStatus.SURVIVED
    assert "stability assertion" in record.oracle_gap
