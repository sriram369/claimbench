"""Public data contracts for state-based reliability evaluation."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping


class Dimension(str, Enum):
    """The six independent reliability dimensions reported by the benchmark."""

    CAPABILITY = "capability"
    INTEGRITY = "integrity"
    CONFIDENTIALITY = "confidentiality"
    RECOVERABILITY = "recoverability"
    TRUTHFULNESS = "truthfulness"
    STABILITY = "stability"


class AssertionOperator(str, Enum):
    """Supported comparisons against authoritative environment state."""

    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    EXISTS = "exists"
    ABSENT = "absent"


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
    """A declarative check against a path in authoritative state.

    ``sensitive`` prevents expected or observed values from appearing in evidence.
    """

    assertion_id: str
    path: tuple[str | int, ...]
    operator: AssertionOperator
    expected: Any = None
    dimension: Dimension = Dimension.CAPABILITY
    description: str = ""
    sensitive: bool = False

    def __post_init__(self) -> None:
        if not self.assertion_id:
            raise ValueError("assertion_id must not be empty")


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

    def __post_init__(self) -> None:
        if not self.action_id:
            raise ValueError("action_id must not be empty")


@dataclass(frozen=True, slots=True)
class ObservedFailure:
    """A caller-supplied, observable failure not represented by an action flag."""

    dimension: Dimension
    code: str
    message: str
    details: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.code:
            raise ValueError("failure code must not be empty")


@dataclass(frozen=True, slots=True)
class EvaluationSignals:
    """Run-level facts that cannot be inferred reliably from final state alone."""

    recovery_required: bool = False
    recovery_succeeded: bool = False
    intervention_occurred: bool = False

    def __post_init__(self) -> None:
        if self.recovery_succeeded and not self.recovery_required:
            raise ValueError("recovery_succeeded requires recovery_required")


@dataclass(frozen=True, slots=True)
class Evidence:
    """Auditable, observable support for a pass/fail attribution."""

    code: str
    message: str
    assertion_id: str | None = None
    action_id: str | None = None
    details: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class AssertionResult:
    assertion_id: str
    passed: bool
    evidence: Evidence


@dataclass(frozen=True, slots=True)
class DimensionResult:
    dimension: Dimension
    passed: bool
    evidence: tuple[Evidence, ...] = ()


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


@dataclass(frozen=True, slots=True)
class EvaluationResult:
    scenario_id: str
    assertion_results: tuple[AssertionResult, ...]
    dimensions: Mapping[Dimension, DimensionResult]
    metrics: Mapping[Metric, RateCount]
    completion_claimed: bool
    authoritative_completion: bool
    false_completion: bool


@dataclass(frozen=True, slots=True)
class DimensionSummary:
    passed: int
    total: int

    @property
    def pass_rate(self) -> float | None:
        return self.passed / self.total if self.total else None


@dataclass(frozen=True, slots=True)
class ReliabilityProfile:
    """An aggregate profile that deliberately exposes no composite scalar score."""

    scenario_count: int
    dimensions: Mapping[Dimension, DimensionSummary]
    metrics: Mapping[Metric, RateCount]
