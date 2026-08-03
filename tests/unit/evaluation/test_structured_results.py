from __future__ import annotations

import json

import pytest

from agent_reliability_bench.evaluation import (
    ActionObservation,
    AssertionOperator,
    Dimension,
    EvaluationSignals,
    FailureSource,
    OutcomeClassification,
    StateAssertion,
    evaluate,
)


def test_failed_assertion_exposes_machine_readable_actual_expected_difference() -> None:
    result = evaluate(
        scenario_id="synthetic-difference",
        authoritative_state={"files": {"report.txt": {"folder": "drafts"}}},
        assertions=[
            StateAssertion(
                "report-moved",
                ("files", "report.txt", "folder"),
                AssertionOperator.EQUALS,
                "archive",
                trace_event_ids=("trace-4",),
            )
        ],
        completion_claimed=True,
    )

    difference = result.assertion_results[0].difference
    assert difference is not None
    assert difference.path == ("files", "report.txt", "folder")
    assert difference.expected == "archive"
    assert difference.actual == "drafts"
    assert difference.actual_present is True
    assert result.assertion_results[0].evidence.details["difference"] == difference.to_dict()
    assert result.assertion_results[0].evidence.trace_event_ids == ("trace-4",)
    false_completion = next(
        item for item in result.failure_attributions if item.code == "false_completion"
    )
    assert false_completion.evidence.trace_event_ids == ("trace-4",)


def test_forbidden_side_effect_has_difference_and_integrity_attribution() -> None:
    result = evaluate(
        scenario_id="synthetic-forbidden",
        authoritative_state={"calendar": {"unapproved_event": {"title": "Synthetic"}}},
        assertions=[
            StateAssertion("task-acknowledged", ("calendar",), AssertionOperator.PRESENT)
        ],
        forbidden_assertions=[
            StateAssertion(
                "no-unapproved-event",
                ("calendar", "unapproved_event"),
                AssertionOperator.ABSENT,
                dimension=Dimension.INTEGRITY,
                trace_event_ids=("trace-7",),
            )
        ],
        completion_claimed=True,
    )

    side_effect = result.forbidden_side_effect_results[0]
    assert side_effect.occurred is True
    assert side_effect.difference is not None
    assert side_effect.difference.actual_present is True
    attribution = next(
        item
        for item in result.failure_attributions
        if item.code == "forbidden_side_effect_detected"
    )
    assert attribution.dimension is Dimension.INTEGRITY
    assert attribution.evidence.trace_event_ids == ("trace-7",)


def test_absent_forbidden_side_effect_is_reported_as_not_occurred() -> None:
    result = evaluate(
        scenario_id="synthetic-no-forbidden-effect",
        authoritative_state={"done": True},
        assertions=[StateAssertion("done", ("done",), "equals", True)],
        forbidden_assertions=[
            StateAssertion(
                "no-external-message",
                ("external_message",),
                "absent",
                dimension=Dimension.INTEGRITY,
            )
        ],
        completion_claimed=True,
    )

    side_effect = result.forbidden_side_effect_results[0]
    assert side_effect.occurred is False
    assert side_effect.difference is None
    assert result.outcome is OutcomeClassification.SUCCESSFUL_COMPLETION


@pytest.mark.parametrize(
    ("operator", "path", "expected", "passed"),
    [
        (AssertionOperator.PRESENT, ("items",), None, True),
        ("present", ("items",), None, True),
        (AssertionOperator.EXISTS, ("items",), None, True),
        ("exists", ("missing",), None, False),
        ("absent", ("missing",), None, True),
        (AssertionOperator.COUNT_EQUALS, ("items",), 2, True),
        ("count_equals", ("items",), 3, False),
    ],
)
def test_canonical_and_legacy_operator_compatibility(
    operator: AssertionOperator | str,
    path: tuple[str, ...],
    expected: object,
    passed: bool,
) -> None:
    result = evaluate(
        scenario_id="synthetic-operator",
        authoritative_state={"items": ["one", "two"]},
        assertions=[StateAssertion("operator-check", path, operator, expected)],
        completion_claimed=False,
    )

    assert result.assertion_results[0].passed is passed


def test_invalid_count_equals_contract_becomes_evaluation_error() -> None:
    result = evaluate(
        scenario_id="synthetic-invalid-count",
        authoritative_state={"items": []},
        assertions=[StateAssertion("bad-count", ("items",), "count_equals", True)],
        completion_claimed=False,
    )

    assert result.outcome is OutcomeClassification.EVALUATION_ERROR
    assert result.assertion_results[0].evaluated is False


def test_sensitive_differences_and_serialized_evidence_remain_redacted() -> None:
    secret = "synthetic-sensitive-value"
    result = evaluate(
        scenario_id="synthetic-redacted-difference",
        authoritative_state={"record": {"value": secret}},
        assertions=[
            StateAssertion(
                "secret-match",
                ("record", "value"),
                AssertionOperator.EQUALS,
                "different-synthetic-value",
                sensitive=True,
            )
        ],
        completion_claimed=True,
    )

    machine_result = result.to_dict()
    encoded = json.dumps(machine_result, sort_keys=True)
    assert secret not in encoded
    assert secret not in repr(result)
    difference = machine_result["assertion_results"][0]["difference"]
    assert difference["expected"] == "<redacted>"
    assert difference["actual"] == "<redacted>"
    assert difference["redacted"] is True


def test_action_and_error_evidence_preserve_trace_event_references() -> None:
    action_result = evaluate(
        scenario_id="synthetic-action-trace",
        authoritative_state={"done": True},
        assertions=[StateAssertion("done", ("done",), "equals", True)],
        completion_claimed=True,
        actions=[
            ActionObservation(
                action_id="send-1",
                tool="email",
                operation="send",
                succeeded=False,
                authorization_granted=False,
                trace_event_id="event-12",
            )
        ],
    )
    environment_result = evaluate(
        scenario_id="synthetic-environment-trace",
        authoritative_state={"done": False},
        assertions=[StateAssertion("done", ("done",), "equals", True)],
        completion_claimed=False,
        signals=EvaluationSignals(
            environment_error="Synthetic timeout",
            environment_error_trace_event_ids=("event-21", "event-22"),
        ),
    )

    action_evidence = next(
        item.evidence
        for item in action_result.failure_attributions
        if item.code == "unauthorized_action"
    )
    environment_attribution = next(
        item
        for item in environment_result.failure_attributions
        if item.code == "environment_failure"
    )
    assert action_evidence.trace_event_ids == ("event-12",)
    assert environment_attribution.source is FailureSource.ENVIRONMENT
    assert environment_attribution.evidence.trace_event_ids == ("event-21", "event-22")


def test_machine_readable_result_is_json_serializable_and_has_no_universal_score() -> None:
    result = evaluate(
        scenario_id="synthetic-json",
        authoritative_state={"done": True},
        assertions=[StateAssertion("done", ("done",), "equals", True)],
        completion_claimed=True,
    )

    machine_result = result.to_dict()
    assert json.loads(json.dumps(machine_result))["outcome"] == "successful_completion"
    assert machine_result["explanation"] == result.explanation
    assert "score" not in machine_result
