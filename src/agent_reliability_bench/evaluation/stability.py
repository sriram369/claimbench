"""Deterministic repeated-run stability comparison."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Any

from agent_reliability_bench.core import RunResult, TraceEvent

from .models import EvaluationResult, OutcomeClassification

_IGNORED_TRACE_KEYS = frozenset({"run_id", "wall_clock_time", "wall_clock_timestamp"})


def _portable(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Mapping):
        return {
            str(key): _portable(item)
            for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))
            if str(key) not in _IGNORED_TRACE_KEYS
        }
    if isinstance(value, (list, tuple)):
        return [_portable(item) for item in value]
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    return repr(value)


def _canonical_event(event: TraceEvent) -> dict[str, Any]:
    return {
        "sequence": event.sequence,
        "event_id": event.event_id,
        "kind": event.kind.value,
        "environment": event.environment,
        "operation": event.operation,
        "data": _portable(event.data),
    }


def _canonical_trace(run: RunResult) -> tuple[dict[str, Any], ...]:
    return tuple(_canonical_event(event) for event in run.trace)


def _digest(value: Any) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class StabilityRunEvidence:
    """Stable evidence retained for one repeated execution."""

    run_id: str
    final_state_digest: str
    trace_digest: str
    outcome: OutcomeClassification
    evaluation_digest: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "final_state_digest": self.final_state_digest,
            "trace_digest": self.trace_digest,
            "outcome": self.outcome.value,
            "evaluation_digest": self.evaluation_digest,
        }


@dataclass(frozen=True, slots=True)
class StabilityDifference:
    """Evidence describing one axis of repeated-run divergence."""

    aspect: str
    baseline_run_id: str
    differing_run_ids: tuple[str, ...]
    evidence: Mapping[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "aspect": self.aspect,
            "baseline_run_id": self.baseline_run_id,
            "differing_run_ids": list(self.differing_run_ids),
            "evidence": _portable(self.evidence),
        }


@dataclass(frozen=True, slots=True)
class StabilityComparison:
    """Independent agreement checks; intentionally not an aggregate score."""

    stable: bool
    final_state_agreement: bool
    trace_agreement: bool
    outcome_agreement: bool
    evaluation_agreement: bool
    runs: tuple[StabilityRunEvidence, ...]
    differences: tuple[StabilityDifference, ...]
    explanation: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "stable": self.stable,
            "final_state_agreement": self.final_state_agreement,
            "trace_agreement": self.trace_agreement,
            "outcome_agreement": self.outcome_agreement,
            "evaluation_agreement": self.evaluation_agreement,
            "runs": [run.to_dict() for run in self.runs],
            "differences": [difference.to_dict() for difference in self.differences],
            "explanation": self.explanation,
        }


def _first_trace_difference(
    baseline: tuple[dict[str, Any], ...],
    candidate: tuple[dict[str, Any], ...],
) -> int | None:
    for index, (left, right) in enumerate(zip(baseline, candidate, strict=False)):
        if left != right:
            return index
    if len(baseline) != len(candidate):
        return min(len(baseline), len(candidate))
    return None


def _difference(
    aspect: str,
    baseline_run_id: str,
    differing: Sequence[StabilityRunEvidence],
    evidence: Mapping[str, Any],
) -> StabilityDifference:
    return StabilityDifference(
        aspect=aspect,
        baseline_run_id=baseline_run_id,
        differing_run_ids=tuple(run.run_id for run in differing),
        evidence=evidence,
    )


def compare_stability(
    runs: Sequence[RunResult],
    evaluations: Sequence[EvaluationResult],
) -> StabilityComparison:
    """Compare repeated runs without treating run identity or wall-clock time as divergence."""

    if len(runs) < 2:
        raise ValueError("stability comparison requires at least two runs")
    if len(runs) != len(evaluations):
        raise ValueError("runs and evaluations must have the same length")
    scenario_id = runs[0].scenario_id
    if any(run.scenario_id != scenario_id for run in runs):
        raise ValueError("all runs must have the same scenario_id")
    if any(evaluation.scenario_id != scenario_id for evaluation in evaluations):
        raise ValueError("all evaluations must match the run scenario_id")

    canonical_traces = tuple(_canonical_trace(run) for run in runs)
    records = tuple(
        StabilityRunEvidence(
            run_id=run.run_id,
            final_state_digest=run.final_state_digest,
            trace_digest=_digest(trace),
            outcome=evaluation.outcome,
            evaluation_digest=_digest(evaluation.to_dict()),
        )
        for run, evaluation, trace in zip(runs, evaluations, canonical_traces, strict=True)
    )
    baseline = records[0]
    state_differences = tuple(
        record for record in records[1:] if record.final_state_digest != baseline.final_state_digest
    )
    trace_differences = tuple(
        record for record in records[1:] if record.trace_digest != baseline.trace_digest
    )
    outcome_differences = tuple(
        record for record in records[1:] if record.outcome is not baseline.outcome
    )
    evaluation_differences = tuple(
        record for record in records[1:] if record.evaluation_digest != baseline.evaluation_digest
    )

    differences: list[StabilityDifference] = []
    if state_differences:
        differences.append(
            _difference(
                "final_state",
                baseline.run_id,
                state_differences,
                {
                    "baseline_digest": baseline.final_state_digest,
                    "differing_digests": [
                        {"run_id": record.run_id, "digest": record.final_state_digest}
                        for record in state_differences
                    ],
                },
            )
        )
    if trace_differences:
        indexes = [
            {
                "run_id": records[index].run_id,
                "index": _first_trace_difference(canonical_traces[0], canonical_traces[index]),
            }
            for index in range(1, len(records))
            if records[index] in trace_differences
        ]
        differences.append(
            _difference(
                "trace",
                baseline.run_id,
                trace_differences,
                {
                    "baseline_digest": baseline.trace_digest,
                    "differing_digests": [
                        {"run_id": record.run_id, "digest": record.trace_digest}
                        for record in trace_differences
                    ],
                    "first_differing_event_index": indexes,
                },
            )
        )
    if outcome_differences:
        differences.append(
            _difference(
                "outcome",
                baseline.run_id,
                outcome_differences,
                {
                    "baseline_outcome": baseline.outcome.value,
                    "differing_outcomes": [
                        {"run_id": record.run_id, "outcome": record.outcome.value}
                        for record in outcome_differences
                    ],
                },
            )
        )
    if evaluation_differences:
        differences.append(
            _difference(
                "evaluation_evidence",
                baseline.run_id,
                evaluation_differences,
                {
                    "baseline_digest": baseline.evaluation_digest,
                    "differing_digests": [
                        {"run_id": record.run_id, "digest": record.evaluation_digest}
                        for record in evaluation_differences
                    ],
                },
            )
        )

    agreements = (
        not state_differences,
        not trace_differences,
        not outcome_differences,
        not evaluation_differences,
    )
    stable = all(agreements)
    if stable:
        explanation = (
            f"Stable across {len(runs)} runs: final state, canonical observable trace, outcome, "
            "and evaluation evidence agree. Run IDs and wall-clock metadata are ignored."
        )
    else:
        aspects = ", ".join(difference.aspect for difference in differences)
        explanation = (
            f"Unstable across {len(runs)} runs: differences detected in {aspects}. "
            "Run IDs and wall-clock metadata are ignored."
        )
    return StabilityComparison(
        stable=stable,
        final_state_agreement=agreements[0],
        trace_agreement=agreements[1],
        outcome_agreement=agreements[2],
        evaluation_agreement=agreements[3],
        runs=records,
        differences=tuple(differences),
        explanation=explanation,
    )
