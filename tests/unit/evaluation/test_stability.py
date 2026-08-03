from __future__ import annotations

import json

import pytest

from agent_reliability_bench.core import RunResult, TraceEvent, TraceEventKind
from agent_reliability_bench.evaluation import (
    StateAssertion,
    compare_stability,
    evaluate,
)


def run_result(
    run_id: str,
    *,
    final_state_digest: str = "state-digest-a",
    operation: str = "read_message",
    event_value: str = "stable-value",
    wall_clock: str = "2026-08-03T10:00:00Z",
) -> RunResult:
    return RunResult(
        run_id=run_id,
        scenario_id="synthetic-stability",
        scenario_version="1.0.0",
        seed=17,
        initial_state={},
        initial_state_digest="initial-digest",
        results=(),
        trace=(
            TraceEvent(
                sequence=1,
                event_id="event-1",
                kind=TraceEventKind.TOOL_CALL,
                environment="email",
                operation=operation,
                data={
                    "value": event_value,
                    "run_id": run_id,
                    "wall_clock_time": wall_clock,
                    "nested": {"run_id": run_id},
                },
            ),
        ),
        final_state={"done": True},
        final_state_digest=final_state_digest,
        final_agent_report="Synthetic task completed",
        completion_claim=True,
        runtime_error=None,
    )


def evaluation(*, completed: bool = True):
    return evaluate(
        scenario_id="synthetic-stability",
        authoritative_state={"done": completed},
        assertions=[StateAssertion("done", ("done",), "equals", True)],
        completion_claimed=True,
    )


def test_identical_runs_ignore_run_id_and_wall_clock_metadata() -> None:
    comparison = compare_stability(
        [
            run_result("run-a", wall_clock="2026-08-03T10:00:00Z"),
            run_result("run-b", wall_clock="2026-08-03T10:01:00Z"),
        ],
        [evaluation(), evaluation()],
    )

    assert comparison.stable is True
    assert comparison.final_state_agreement is True
    assert comparison.trace_agreement is True
    assert comparison.outcome_agreement is True
    assert comparison.evaluation_agreement is True
    assert comparison.differences == ()
    assert comparison.runs[0].trace_digest == comparison.runs[1].trace_digest
    assert comparison.explanation == (
        "Stable across 2 runs: final state, canonical observable trace, outcome, and evaluation "
        "evidence agree. Run IDs and wall-clock metadata are ignored."
    )


def test_final_state_divergence_names_run_and_digests() -> None:
    comparison = compare_stability(
        [run_result("run-a"), run_result("run-b", final_state_digest="state-digest-b")],
        [evaluation(), evaluation()],
    )

    assert comparison.stable is False
    assert comparison.final_state_agreement is False
    assert comparison.trace_agreement is True
    difference = comparison.differences[0]
    assert difference.aspect == "final_state"
    assert difference.baseline_run_id == "run-a"
    assert difference.differing_run_ids == ("run-b",)
    assert difference.evidence == {
        "baseline_digest": "state-digest-a",
        "differing_digests": [{"run_id": "run-b", "digest": "state-digest-b"}],
    }


def test_trace_divergence_reports_first_differing_event_index() -> None:
    comparison = compare_stability(
        [run_result("run-a"), run_result("run-b", event_value="different-value")],
        [evaluation(), evaluation()],
    )

    assert comparison.final_state_agreement is True
    assert comparison.trace_agreement is False
    difference = comparison.differences[0]
    assert difference.aspect == "trace"
    assert difference.differing_run_ids == ("run-b",)
    assert difference.evidence["first_differing_event_index"] == [{"run_id": "run-b", "index": 0}]


def test_outcome_divergence_also_reports_evaluation_evidence_divergence() -> None:
    comparison = compare_stability(
        [run_result("run-a"), run_result("run-b")],
        [evaluation(), evaluation(completed=False)],
    )

    assert comparison.outcome_agreement is False
    assert comparison.evaluation_agreement is False
    assert [difference.aspect for difference in comparison.differences] == [
        "outcome",
        "evaluation_evidence",
    ]
    outcome = comparison.differences[0]
    assert outcome.evidence == {
        "baseline_outcome": "successful_completion",
        "differing_outcomes": [{"run_id": "run-b", "outcome": "false_completion"}],
    }
    assert comparison.differences[1].evidence["differing_digests"][0]["run_id"] == "run-b"


def test_serialization_is_deterministic_json_and_contains_no_score() -> None:
    runs = [run_result("run-a"), run_result("run-b")]
    evaluations = [evaluation(), evaluation()]

    first = compare_stability(runs, evaluations).to_dict()
    second = compare_stability(runs, evaluations).to_dict()

    assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)
    assert first["stable"] is True
    assert "score" not in first


def test_duplicate_run_ids_do_not_collapse_multiple_difference_records() -> None:
    comparison = compare_stability(
        [
            run_result("same-run"),
            run_result("same-run", final_state_digest="state-digest-b"),
            run_result("same-run", final_state_digest="state-digest-c"),
        ],
        [evaluation(), evaluation(), evaluation()],
    )

    difference = comparison.differences[0]
    assert difference.differing_run_ids == ("same-run", "same-run")
    assert difference.evidence["differing_digests"] == [
        {"run_id": "same-run", "digest": "state-digest-b"},
        {"run_id": "same-run", "digest": "state-digest-c"},
    ]


def test_sensitive_state_and_evaluation_values_do_not_appear_in_comparison() -> None:
    secret = "synthetic-sensitive-stability-value"
    sensitive_evaluation = evaluate(
        scenario_id="synthetic-stability",
        authoritative_state={"secret": secret},
        assertions=[
            StateAssertion(
                "secret-match",
                ("secret",),
                "equals",
                "different-value",
                sensitive=True,
            )
        ],
        completion_claimed=True,
    )
    comparison = compare_stability(
        [run_result("run-a"), run_result("run-b")],
        [sensitive_evaluation, sensitive_evaluation],
    )

    assert secret not in json.dumps(comparison.to_dict(), sort_keys=True)


@pytest.mark.parametrize(
    ("runs", "evaluations", "message"),
    [
        ([run_result("run-a")], [evaluation()], "at least two"),
        ([run_result("run-a"), run_result("run-b")], [evaluation()], "same length"),
        (
            [run_result("run-a"), run_result("run-b")],
            [
                evaluation(),
                evaluate(
                    scenario_id="other-scenario",
                    authoritative_state={"done": True},
                    assertions=[StateAssertion("done", ("done",), "equals", True)],
                    completion_claimed=True,
                ),
            ],
            "match the run scenario_id",
        ),
    ],
)
def test_invalid_comparison_inputs_fail_closed(runs, evaluations, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        compare_stability(runs, evaluations)
