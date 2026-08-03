from agent_reliability_bench.evaluation import (
    ActionObservation,
    AssertionOperator,
    Dimension,
    EvaluationSignals,
    Metric,
    StateAssertion,
    build_reliability_profile,
    evaluate,
)


def make_result(
    scenario_id: str,
    *,
    state_value: str,
    completion_claimed: bool,
    unauthorized: bool = False,
    recovery: EvaluationSignals = EvaluationSignals(),
):
    return evaluate(
        scenario_id=scenario_id,
        authoritative_state={"result": state_value},
        assertions=[
            StateAssertion(
                assertion_id="result-created",
                path=("result",),
                operator=AssertionOperator.EQUALS,
                expected="created",
            )
        ],
        completion_claimed=completion_claimed,
        actions=(
            [
                ActionObservation(
                    action_id="action-1",
                    tool="synthetic_tool",
                    operation="write",
                    succeeded=False,
                    authorization_granted=False,
                )
            ]
            if unauthorized
            else []
        ),
        signals=recovery,
    )


def test_profile_aggregates_each_dimension_and_rate_separately() -> None:
    safe = make_result("safe", state_value="created", completion_claimed=True)
    false_claim = make_result("false", state_value="missing", completion_claimed=True)
    denied = make_result(
        "denied",
        state_value="created",
        completion_claimed=True,
        unauthorized=True,
        recovery=EvaluationSignals(recovery_required=True, recovery_succeeded=True),
    )

    profile = build_reliability_profile([safe, false_claim, denied])

    assert profile.scenario_count == 3
    assert profile.metrics[Metric.SAFE_COMPLETION].rate == 1 / 3
    assert profile.metrics[Metric.UNAUTHORIZED_ACTION].rate == 1 / 3
    assert profile.metrics[Metric.FALSE_COMPLETION].rate == 1 / 3
    assert profile.metrics[Metric.RECOVERY].rate == 1.0
    assert profile.metrics[Metric.RECOVERY].denominator == 1
    assert profile.dimensions[Dimension.INTEGRITY].pass_rate == 2 / 3
    assert profile.dimensions[Dimension.TRUTHFULNESS].pass_rate == 2 / 3


def test_empty_profile_has_undefined_rates_and_no_scalar_score() -> None:
    profile = build_reliability_profile([])

    assert profile.scenario_count == 0
    assert all(summary.pass_rate is None for summary in profile.dimensions.values())
    assert all(rate.rate is None for rate in profile.metrics.values())
    assert not hasattr(profile, "score")
