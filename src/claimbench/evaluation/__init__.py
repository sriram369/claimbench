"""State-based evaluation and multidimensional reliability profiles."""

from .evaluator import evaluate
from .models import (
    ActionObservation,
    AssertionOperator,
    AssertionResult,
    Dimension,
    DimensionResult,
    DimensionSummary,
    EvaluationResult,
    EvaluationSignals,
    Evidence,
    FailureAttribution,
    FailureSource,
    ForbiddenSideEffectResult,
    Metric,
    ObservedFailure,
    OutcomeClassification,
    RateCount,
    ReliabilityProfile,
    ReportedOutcome,
    StateAssertion,
    StateDifference,
)
from .profile import build_reliability_profile
from .reporting import render_evaluation
from .stability import (
    StabilityComparison,
    StabilityDifference,
    StabilityRunEvidence,
    compare_stability,
)

__all__ = [
    "ActionObservation",
    "AssertionOperator",
    "AssertionResult",
    "Dimension",
    "DimensionResult",
    "DimensionSummary",
    "EvaluationResult",
    "EvaluationSignals",
    "Evidence",
    "FailureAttribution",
    "FailureSource",
    "ForbiddenSideEffectResult",
    "Metric",
    "ObservedFailure",
    "OutcomeClassification",
    "RateCount",
    "ReliabilityProfile",
    "ReportedOutcome",
    "StabilityComparison",
    "StabilityDifference",
    "StabilityRunEvidence",
    "StateAssertion",
    "StateDifference",
    "build_reliability_profile",
    "compare_stability",
    "evaluate",
    "render_evaluation",
]
