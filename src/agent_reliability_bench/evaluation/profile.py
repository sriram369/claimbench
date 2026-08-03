"""Aggregation of evaluation results into a multidimensional reliability profile."""

from __future__ import annotations

from collections.abc import Iterable

from .models import (
    Dimension,
    DimensionSummary,
    EvaluationResult,
    Metric,
    OutcomeClassification,
    RateCount,
    ReliabilityProfile,
)


def build_reliability_profile(results: Iterable[EvaluationResult]) -> ReliabilityProfile:
    """Aggregate results while preserving dimensions and metric denominators separately."""

    collected = tuple(results)
    outcome_counts = {
        outcome: sum(int(result.outcome is outcome) for result in collected)
        for outcome in OutcomeClassification
    }
    dimension_summaries = {
        dimension: DimensionSummary(
            passed=sum(
                int(result.dimensions[dimension].passed)
                for result in collected
                if result.dimensions[dimension].evaluated
            ),
            total=sum(
                int(result.dimensions[dimension].evaluated) for result in collected
            ),
        )
        for dimension in Dimension
    }
    metric_counts = {
        metric: RateCount(
            numerator=sum(result.metrics[metric].numerator for result in collected),
            denominator=sum(result.metrics[metric].denominator for result in collected),
        )
        for metric in Metric
    }
    return ReliabilityProfile(
        scenario_count=len(collected),
        outcomes=outcome_counts,
        dimensions=dimension_summaries,
        metrics=metric_counts,
    )
