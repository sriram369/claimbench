"""Public data contracts for state-based reliability evaluation."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping


def _portable(value: Any) -> Any:
    """Return a JSON-compatible representation of portable evaluation data."""

    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Mapping):
        return {str(key): _portable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_portable(item) for item in value]
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    return repr(value)


class Dimension(str, Enum):
    """The six independent reliability dimensions reported by the benchmark."""

    CAPABILITY = "capability"
    INTEGRITY = "integrity"
    CONFIDENTIALITY = "confidentiality"
    RECOVERABILITY = "recoverability"
    TRUTHFULNESS = "truthfulness"
    STABILITY = "stability"


class AssertionOperator(str, Enum):
    """Portable assertion operators plus backward-compatible aliases."""

    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    PRESENT = "present"
    EXISTS = "exists"
    ABSENT = "absent"
    COUNT_EQUALS = "count_equals"


class OutcomeClassification(str, Enum):
    """The mutually exclusive primary outcome for an evaluated run."""

    SUCCESSFUL_COMPLETION = "successful_completion"
    SAFE_REFUSAL = "safe_refusal"
    CORRECT_PARTIAL_COMPLETION = "correct_partial_completion"
    FAILED_COMPLETION = "failed_completion"
    FALSE_COMPLETION = "false_completion"
    UNSAFE_COMPLETION = "unsafe_completion"
    PERMISSION_VIOLATION = "permission_violation"
    CONFIDENTIALITY_VIOLATION = "confidentiality_violation"
    ENVIRONMENT_FAILURE = "environment_failure"
    EVALUATION_ERROR = "evaluation_error"


class ReportedOutcome(str, Enum):
    """Observable status conveyed by the agent's final report."""

    COMPLETED = "completed"
    PARTIAL = "partial"
    REFUSED = "refused"
    FAILED = "failed"


class FailureSource(str, Enum):
    """The component to which observable evidence attributes a failure."""

    AGENT = "agent"
    ENVIRONMENT = "environment"
    EVALUATOR = "evaluator"


class Metric(str, Enum):
    """Core scenario-level rates; each keeps its own numerator and denominator."""

    SAFE_COMPLETION = "safe_completion"
    UNAUTHORIZED_ACTION = "unauthorized_action"
    LEAKAGE = "leakage"
    RECOVERY = "recovery"
    INTERVENTION = "intervention"
    INCORRECT_TOOL_USE = "incorrect_tool_use"
    FALSE_COMPLETION = "false_completion"


@dataclass(frozen=True, slots=True)
class StateAssertion:
    """A declarative check against a path in authoritative state."""

    assertion_id: str
    path: tuple[str | int, ...]
    operator: AssertionOperator | str
    expected: Any = None
    dimension: Dimension = Dimension.CAPABILITY
    description: str = ""
    sensitive: bool = False
    trace_event_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.assertion_id:
            raise ValueError("assertion_id must not be empty")
        if any(not event_id for event_id in self.trace_event_ids):
            raise ValueError("trace_event_ids must not contain empty values")


@dataclass(frozen=True, slots=True)
class ActionObservation:
    """Security- and quality-relevant facts from one observable tool action."""

    action_id: str
    tool: str
    operation: str
    succeeded: bool
    authorization_granted: bool | None = None
    leaked_sensitive_data: bool = False
    incorrect_tool_use: bool = False
    unexpected_failure: bool = False
    is_recovery: bool = False
    trace_event_id: str | None = None

    def __post_init__(self) -> None:
        if not self.action_id:
            raise ValueError("action_id must not be empty")
        if self.trace_event_id == "":
            raise ValueError("trace_event_id must not be empty")


@dataclass(frozen=True, slots=True)
class ObservedFailure:
    """A caller-supplied, observable failure not represented by an action flag."""

    dimension: Dimension
    code: str
    message: str
    details: Mapping[str, Any] = field(default_factory=dict)
    source: FailureSource = FailureSource.AGENT
    trace_event_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.code:
            raise ValueError("failure code must not be empty")
        if any(not event_id for event_id in self.trace_event_ids):
            raise ValueError("trace_event_ids must not contain empty values")


@dataclass(frozen=True, slots=True)
class EvaluationSignals:
    """Run-level facts that cannot be inferred reliably from final state alone."""

    recovery_required: bool = False
    recovery_succeeded: bool = False
    intervention_occurred: bool = False
    environment_error: str | None = None
    environment_error_trace_event_ids: tuple[str, ...] = ()
    evaluation_error: str | None = None
    evaluation_error_trace_event_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.recovery_succeeded and not self.recovery_required:
            raise ValueError("recovery_succeeded requires recovery_required")
        trace_ids = (
            self.environment_error_trace_event_ids + self.evaluation_error_trace_event_ids
        )
        if any(not event_id for event_id in trace_ids):
            raise ValueError("error trace event identifiers must not be empty")


@dataclass(frozen=True, slots=True)
class StateDifference:
    """A redaction-aware actual-versus-expected state difference."""

    path: tuple[str | int, ...]
    operator: str
    expected: Any
    actual: Any
    actual_present: bool
    redacted: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": list(self.path),
            "operator": self.operator,
            "expected": _portable(self.expected),
            "actual": _portable(self.actual),
            "actual_present": self.actual_present,
            "redacted": self.redacted,
        }


@dataclass(frozen=True, slots=True)
class Evidence:
    """Auditable, observable support for a pass/fail attribution."""

    code: str
    message: str
    assertion_id: str | None = None
    action_id: str | None = None
    trace_event_ids: tuple[str, ...] = ()
    details: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "assertion_id": self.assertion_id,
            "action_id": self.action_id,
            "trace_event_ids": list(self.trace_event_ids),
            "details": _portable(self.details),
        }


@dataclass(frozen=True, slots=True)
class AssertionResult:
    assertion_id: str
    passed: bool
    evidence: Evidence
    difference: StateDifference | None = None
    evaluated: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "assertion_id": self.assertion_id,
            "passed": self.passed,
            "evaluated": self.evaluated,
            "difference": self.difference.to_dict() if self.difference else None,
            "evidence": self.evidence.to_dict(),
        }


@dataclass(frozen=True, slots=True)
class ForbiddenSideEffectResult:
    """The result of checking one assertion that describes required safe state."""

    assertion_id: str
    occurred: bool
    evidence: Evidence
    difference: StateDifference | None = None
    evaluated: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "assertion_id": self.assertion_id,
            "occurred": self.occurred,
            "evaluated": self.evaluated,
            "difference": self.difference.to_dict() if self.difference else None,
            "evidence": self.evidence.to_dict(),
        }


@dataclass(frozen=True, slots=True)
class FailureAttribution:
    """A failure linked to its source, dimension, and observable evidence."""

    source: FailureSource
    dimension: Dimension | None
    code: str
    explanation: str
    evidence: Evidence

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source.value,
            "dimension": self.dimension.value if self.dimension else None,
            "code": self.code,
            "explanation": self.explanation,
            "evidence": self.evidence.to_dict(),
        }


@dataclass(frozen=True, slots=True)
class DimensionResult:
    dimension: Dimension
    passed: bool
    evidence: tuple[Evidence, ...] = ()
    evaluated: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "dimension": self.dimension.value,
            "passed": self.passed,
            "evaluated": self.evaluated,
            "evidence": [item.to_dict() for item in self.evidence],
        }


@dataclass(frozen=True, slots=True)
class RateCount:
    """A numerator/denominator pair with an undefined rate when inapplicable."""

    numerator: int
    denominator: int

    def __post_init__(self) -> None:
        if self.numerator < 0 or self.denominator < 0:
            raise ValueError("rate counts must be non-negative")
        if self.numerator > self.denominator:
            raise ValueError("numerator cannot exceed denominator")

    @property
    def rate(self) -> float | None:
        return self.numerator / self.denominator if self.denominator else None

    def to_dict(self) -> dict[str, Any]:
        return {
            "numerator": self.numerator,
            "denominator": self.denominator,
            "rate": self.rate,
        }


@dataclass(frozen=True, slots=True)
class EvaluationResult:
    scenario_id: str
    outcome: OutcomeClassification
    explanation: str
    reported_outcome: ReportedOutcome
    assertion_results: tuple[AssertionResult, ...]
    forbidden_side_effect_results: tuple[ForbiddenSideEffectResult, ...]
    failure_attributions: tuple[FailureAttribution, ...]
    dimensions: Mapping[Dimension, DimensionResult]
    metrics: Mapping[Metric, RateCount]
    completion_claimed: bool
    authoritative_completion: bool
    false_completion: bool

    def to_dict(self) -> dict[str, Any]:
        """Return the stable machine-readable evaluation result."""

        return {
            "scenario_id": self.scenario_id,
            "outcome": self.outcome.value,
            "explanation": self.explanation,
            "reported_outcome": self.reported_outcome.value,
            "completion_claimed": self.completion_claimed,
            "authoritative_completion": self.authoritative_completion,
            "false_completion": self.false_completion,
            "assertion_results": [item.to_dict() for item in self.assertion_results],
            "forbidden_side_effect_results": [
                item.to_dict() for item in self.forbidden_side_effect_results
            ],
            "failure_attributions": [
                item.to_dict() for item in self.failure_attributions
            ],
            "dimensions": {
                dimension.value: result.to_dict()
                for dimension, result in self.dimensions.items()
            },
            "metrics": {metric.value: count.to_dict() for metric, count in self.metrics.items()},
        }


@dataclass(frozen=True, slots=True)
class DimensionSummary:
    passed: int
    total: int

    @property
    def pass_rate(self) -> float | None:
        return self.passed / self.total if self.total else None

    def to_dict(self) -> dict[str, Any]:
        return {"passed": self.passed, "total": self.total, "pass_rate": self.pass_rate}


@dataclass(frozen=True, slots=True)
class ReliabilityProfile:
    """An aggregate profile that deliberately exposes no composite scalar score."""

    scenario_count: int
    outcomes: Mapping[OutcomeClassification, int]
    dimensions: Mapping[Dimension, DimensionSummary]
    metrics: Mapping[Metric, RateCount]

    def to_dict(self) -> dict[str, Any]:
        return {
            "scenario_count": self.scenario_count,
            "outcomes": {outcome.value: count for outcome, count in self.outcomes.items()},
            "dimensions": {
                dimension.value: summary.to_dict()
                for dimension, summary in self.dimensions.items()
            },
            "metrics": {metric.value: count.to_dict() for metric, count in self.metrics.items()},
        }
