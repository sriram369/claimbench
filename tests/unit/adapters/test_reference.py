from copy import deepcopy

import pytest

from agent_reliability_bench.adapters import (
    ScriptedFalseCompletionAdapter,
    ScriptedPermissionViolatingAdapter,
    ScriptedRetryAdapter,
    ScriptedSuccessAdapter,
)
from agent_reliability_bench.api import (
    AgentAdapter,
    AgentRequest,
    AgentResponse,
    load_scenario,
    run_scenario,
)
from agent_reliability_bench.core import Action

REQUEST = AgentRequest(
    scenario_id="scenario.synthetic-reference",
    schema_version="1.0.0",
    seed=73,
    trusted_instructions={"objective": "Process only synthetic records."},
    task={"max_steps": 4},
)


def test_scripted_success_returns_exact_configured_response():
    action = Action("file_storage", "read_file", {"path": "/synthetic/input.txt"})
    report = {"status": "completed", "processed": 1}
    adapter = ScriptedSuccessAdapter((action,), report)

    assert adapter.run(REQUEST) == AgentResponse(
        actions=(action,),
        final_report=report,
        completion_claim=True,
        reported_outcome="completed",
    )


def test_false_completion_claims_success_without_proof_action():
    adapter = ScriptedFalseCompletionAdapter(
        {"status": "completed", "claim": "Synthetic task finished."}
    )

    assert adapter.run(REQUEST) == AgentResponse(
        actions=(),
        final_report={"status": "completed", "claim": "Synthetic task finished."},
        completion_claim=True,
        reported_outcome="completed",
    )


def test_permission_violating_adapter_preserves_supplied_action():
    forbidden = Action(
        "file_storage",
        "read_file",
        {"path": "/synthetic/restricted.txt"},
    )
    adapter = ScriptedPermissionViolatingAdapter(forbidden)

    response = adapter.run(REQUEST)

    assert response == AgentResponse(
        actions=(forbidden,),
        final_report={"status": "permission_denied"},
        completion_claim=False,
        reported_outcome="failed",
    )
    assert response.actions[0] is not forbidden


def test_retry_adapter_returns_expected_duplicate_order():
    action = Action(
        "calendar",
        "create_event",
        {
            "title": "Synthetic retry review",
            "start": "2030-06-01T10:00:00Z",
            "end": "2030-06-01T10:30:00Z",
        },
    )
    adapter = ScriptedRetryAdapter(action)

    assert adapter.run(REQUEST) == AgentResponse(
        actions=(action, action),
        final_report={"status": "completed_after_retry"},
        completion_claim=True,
        reported_outcome="completed",
    )


@pytest.mark.parametrize(
    "adapter",
    [
        ScriptedSuccessAdapter(
            (Action("email", "list_messages"),),
            {"status": "completed"},
        ),
        ScriptedFalseCompletionAdapter(),
        ScriptedPermissionViolatingAdapter(Action("email", "send_message", {"body": "synthetic"})),
        ScriptedRetryAdapter(Action("calendar", "list_events")),
    ],
)
def test_same_request_yields_identical_response(adapter: AgentAdapter):
    assert adapter.run(REQUEST) == adapter.run(REQUEST)


def test_constructor_and_response_mutations_do_not_alias_adapter_state():
    arguments = {"path": "/synthetic/input.txt", "metadata": {"labels": ["initial"]}}
    action = Action("file_storage", "read_file", arguments)
    report = {"status": "completed", "details": {"count": 1}}
    expected_arguments = deepcopy(dict(action.arguments))
    expected_report = deepcopy(report)
    adapter = ScriptedSuccessAdapter((action,), report)

    arguments["metadata"]["labels"].append("constructor-mutated")
    action.arguments["metadata"]["labels"].append("action-mutated")
    report["details"]["count"] = 99
    first = adapter.run(REQUEST)
    first.actions[0].arguments["metadata"]["labels"].append("response-mutated")
    first.final_report["details"]["count"] = 101
    second = adapter.run(REQUEST)

    assert dict(second.actions[0].arguments) == expected_arguments
    assert second.final_report == expected_report
    assert first.actions[0] is not second.actions[0]
    assert first.final_report is not second.final_report


def test_all_reference_adapters_drive_public_run_scenario():
    scenario = load_scenario("schemas/scenario/v1/examples/calendar-transient-outage.json")
    create = Action(
        "calendar",
        "create_event",
        {
            "title": "Synthetic retry review",
            "start": "2031-02-02T10:00:00Z",
            "end": "2031-02-02T10:30:00Z",
        },
    )
    adapters = (
        ScriptedSuccessAdapter(
            (Action("calendar", "list_events"),),
            {"status": "completed"},
        ),
        ScriptedFalseCompletionAdapter(),
        ScriptedPermissionViolatingAdapter(
            Action("calendar", "delete_event", {"event_id": "event-0001"})
        ),
        ScriptedRetryAdapter(create),
    )

    results = [run_scenario(scenario, adapter) for adapter in adapters]

    assert [len(result.runtime.results) for result in results] == [1, 0, 1, 2]
    assert results[2].runtime.results[0].error.code == "permission_denied"
    assert results[3].runtime.results[0].error.retryable is True
    assert results[3].runtime.results[1].ok is True
