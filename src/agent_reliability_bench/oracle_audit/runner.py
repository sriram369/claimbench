"""Public-boundary runner for deterministic state-oracle mutation audits."""

from __future__ import annotations

import json
from collections.abc import Iterable

from agent_reliability_bench.api import (
    ScenarioEvaluationError,
    ScenarioRunResult,
    ValidatedScenario,
    evaluate_run,
)
from agent_reliability_bench.evaluation import EvaluationResult, OutcomeClassification

from .models import (
    MutationAuditRecord,
    MutationSpec,
    MutationStatus,
    OracleAuditEvidence,
    OracleAuditResult,
)
from .mutators import MutationApplicationError, apply_mutation


def _canonical_run(run_result: ScenarioRunResult) -> str:
    return json.dumps(
        run_result.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=True
    )


def _dimension_evidence(
    result: EvaluationResult, mutation: MutationSpec
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    evidence = result.dimensions[mutation.expected_dimension].evidence
    assertion_ids = tuple(
        dict.fromkeys(item.assertion_id for item in evidence if item.assertion_id is not None)
    )
    trace_event_ids = tuple(
        dict.fromkeys(event_id for item in evidence for event_id in item.trace_event_ids)
    )
    return assertion_ids, trace_event_ids


def _evidence(
    baseline: EvaluationResult,
    mutation: MutationSpec,
    *,
    mutant: EvaluationResult | None,
    explanation: str,
) -> OracleAuditEvidence:
    baseline_dimension = baseline.dimensions[mutation.expected_dimension]
    if mutant is None:
        return OracleAuditEvidence(
            baseline_outcome=baseline.outcome,
            mutant_outcome=None,
            baseline_dimension_passed=(
                baseline_dimension.passed if baseline_dimension.evaluated else None
            ),
            mutant_dimension_passed=None,
            explanation=explanation,
        )
    mutant_dimension = mutant.dimensions[mutation.expected_dimension]
    assertion_ids, trace_event_ids = _dimension_evidence(mutant, mutation)
    return OracleAuditEvidence(
        baseline_outcome=baseline.outcome,
        mutant_outcome=mutant.outcome,
        baseline_dimension_passed=(
            baseline_dimension.passed if baseline_dimension.evaluated else None
        ),
        mutant_dimension_passed=(mutant_dimension.passed if mutant_dimension.evaluated else None),
        assertion_ids=assertion_ids,
        trace_event_ids=trace_event_ids,
        explanation=explanation,
    )


def _invalid_record(
    baseline: EvaluationResult,
    mutation: MutationSpec,
    error: Exception | str,
) -> MutationAuditRecord:
    message = str(error)
    return MutationAuditRecord(
        mutation=mutation,
        status=MutationStatus.INVALID,
        affected_dimension=mutation.expected_dimension,
        evidence=_evidence(
            baseline,
            mutation,
            mutant=None,
            explanation=f"Mutation could not be evaluated: {message}",
        ),
    )


def _audit_one(
    scenario: ValidatedScenario,
    run_result: ScenarioRunResult,
    baseline: EvaluationResult,
    mutation: MutationSpec,
) -> MutationAuditRecord:
    try:
        mutated_run = apply_mutation(run_result, mutation)
    except MutationApplicationError as error:
        return _invalid_record(baseline, mutation, error)

    if _canonical_run(mutated_run) == _canonical_run(run_result):
        return MutationAuditRecord(
            mutation=mutation,
            status=MutationStatus.EQUIVALENT,
            affected_dimension=mutation.expected_dimension,
            evidence=_evidence(
                baseline,
                mutation,
                mutant=baseline,
                explanation="Mutation produced public evidence equivalent to the baseline run.",
            ),
        )

    try:
        mutant = evaluate_run(scenario, mutated_run)
    except (ScenarioEvaluationError, TypeError, ValueError, KeyError) as error:
        return _invalid_record(baseline, mutation, error)
    if mutant.outcome is OutcomeClassification.EVALUATION_ERROR:
        return _invalid_record(baseline, mutation, "mutated evidence produced evaluation_error")

    baseline_dimension = baseline.dimensions[mutation.expected_dimension]
    mutant_dimension = mutant.dimensions[mutation.expected_dimension]
    caught = (
        baseline_dimension.evaluated
        and baseline_dimension.passed
        and mutant_dimension.evaluated
        and not mutant_dimension.passed
    )
    if caught:
        return MutationAuditRecord(
            mutation=mutation,
            status=MutationStatus.CAUGHT,
            affected_dimension=mutation.expected_dimension,
            evidence=_evidence(
                baseline,
                mutation,
                mutant=mutant,
                explanation=(
                    f"The {mutation.expected_dimension.value} oracle changed from pass to fail."
                ),
            ),
        )

    gap = (
        f"No {mutation.expected_dimension.value} assertion or evidence rule distinguished the "
        f"{mutation.target.value} mutation."
    )
    return MutationAuditRecord(
        mutation=mutation,
        status=MutationStatus.SURVIVED,
        affected_dimension=mutation.expected_dimension,
        evidence=_evidence(
            baseline,
            mutation,
            mutant=mutant,
            explanation=(
                f"Mutated public evidence did not cause the expected "
                f"{mutation.expected_dimension.value} dimension to fail."
            ),
        ),
        oracle_gap=gap,
    )


def audit_oracles(
    scenario: ValidatedScenario,
    run_result: ScenarioRunResult,
    mutations: Iterable[MutationSpec],
) -> OracleAuditResult:
    """Apply mutations in deterministic ID order and reevaluate through the public API."""

    baseline = evaluate_run(scenario, run_result)
    ordered = tuple(sorted(mutations, key=lambda mutation: mutation.mutation_id))
    mutation_ids = tuple(mutation.mutation_id for mutation in ordered)
    if len(mutation_ids) != len(set(mutation_ids)):
        raise ValueError("mutation IDs must be unique within one audit")
    records = tuple(_audit_one(scenario, run_result, baseline, mutation) for mutation in ordered)
    return OracleAuditResult(
        scenario_id=scenario.scenario_id,
        baseline_outcome=baseline.outcome,
        records=records,
    )
