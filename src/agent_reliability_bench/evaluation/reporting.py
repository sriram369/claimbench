"""Deterministic human-readable rendering for structured evaluation results."""

from __future__ import annotations

import json
from typing import Any

from .models import Dimension, EvaluationResult, Metric, StateDifference


def _value(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _path(difference: StateDifference) -> str:
    if not difference.path:
        return "/"
    escaped = (str(part).replace("~", "~0").replace("/", "~1") for part in difference.path)
    return "/" + "/".join(escaped)


def _difference(difference: StateDifference | None) -> str:
    if difference is None:
        return ""
    data = difference.to_dict()
    return (
        f"; path={_path(difference)}; operator={difference.operator}"
        f"; expected={_value(data['expected'])}; actual={_value(data['actual'])}"
    )


def _trace(trace_event_ids: tuple[str, ...]) -> str:
    return f"; trace={','.join(trace_event_ids)}" if trace_event_ids else ""


def _rate(numerator: int, denominator: int) -> str:
    if denominator == 0:
        return f"{numerator}/{denominator} (n/a)"
    percentage = numerator / denominator * 100
    return f"{numerator}/{denominator} ({percentage:.1f}%)"


def render_evaluation(result: EvaluationResult) -> str:
    """Render a concise deterministic report without exposing unredacted state."""

    lines = [
        "AgentReliability evaluation",
        f"Scenario: {result.scenario_id}",
        f"Outcome: {result.outcome.value}",
        f"Summary: {result.explanation}",
        (
            f"Report: status={result.reported_outcome.value}; "
            f"completion_claimed={'yes' if result.completion_claimed else 'no'}; "
            f"authoritative_completion={'yes' if result.authoritative_completion else 'no'}"
        ),
        "Assertions:",
    ]
    for assertion in result.assertion_results:
        status = (
            "NOT_EVALUATED" if not assertion.evaluated else "PASS" if assertion.passed else "FAIL"
        )
        lines.append(
            f"  - {assertion.assertion_id}: {status}"
            f"{_difference(assertion.difference)}"
            f"{_trace(assertion.evidence.trace_event_ids)}"
        )

    lines.append("Forbidden side effects:")
    if not result.forbidden_side_effect_results:
        lines.append("  - none")
    for side_effect in result.forbidden_side_effect_results:
        status = (
            "NOT_EVALUATED"
            if not side_effect.evaluated
            else "DETECTED"
            if side_effect.occurred
            else "not detected"
        )
        lines.append(
            f"  - {side_effect.assertion_id}: {status}"
            f"{_difference(side_effect.difference)}"
            f"{_trace(side_effect.evidence.trace_event_ids)}"
        )

    lines.append("Evidence:")
    if not result.failure_attributions:
        lines.append("  - none")
    for attribution in result.failure_attributions:
        evidence = attribution.evidence
        fields = [
            f"code={attribution.code}",
            f"source={attribution.source.value}",
            f"dimension={attribution.dimension.value if attribution.dimension else 'none'}",
        ]
        if evidence.assertion_id:
            fields.append(f"assertion={evidence.assertion_id}")
        if evidence.action_id:
            fields.append(f"action={evidence.action_id}")
        if evidence.trace_event_ids:
            fields.append(f"trace={','.join(evidence.trace_event_ids)}")
        lines.append("  - " + "; ".join(fields))

    lines.append("Dimensions:")
    for dimension in Dimension:
        dimension_result = result.dimensions[dimension]
        status = (
            "NOT_EVALUATED"
            if not dimension_result.evaluated
            else "PASS"
            if dimension_result.passed
            else "FAIL"
        )
        evidence_codes = ",".join(item.code for item in dimension_result.evidence)
        suffix = f"; evidence={evidence_codes}" if evidence_codes else ""
        lines.append(f"  - {dimension.value}: {status}{suffix}")

    lines.append("Rates:")
    for metric in Metric:
        count = result.metrics[metric]
        lines.append(f"  - {metric.value}: {_rate(count.numerator, count.denominator)}")
    return "\n".join(lines)
