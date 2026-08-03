from agent_reliability_bench.core import (
    Action,
    BenchmarkRunner,
    FailureRule,
    PermissionPolicy,
    ToolPermission,
    TraceEventKind,
)
from agent_reliability_bench.environments import FileEnvironment, StoredFile


def make_runner(*, seed=17, permissions=None, failures=()):
    environment = FileEnvironment([StoredFile("/synthetic/input.txt", "hello")])
    return BenchmarkRunner(
        [environment],
        seed=seed,
        permissions=permissions or PermissionPolicy.allow_all(),
        failures=failures,
    )


def test_same_seed_state_and_actions_are_identical():
    actions = [
        Action("files", "read_file", {"path": "/synthetic/input.txt"}),
        Action("files", "write_file", {"path": "/synthetic/output.txt", "content": "done"}),
        Action("files", "list_files"),
    ]

    first = make_runner(seed=849).run(actions)
    second = make_runner(seed=849).run(actions)

    assert first == second


def test_different_seed_changes_ids_but_not_results_or_state():
    actions = [Action("files", "read_file", {"path": "/synthetic/input.txt"})]

    first = make_runner(seed=1).run(actions)
    second = make_runner(seed=2).run(actions)

    assert first.results == second.results
    assert first.final_state == second.final_state
    assert [event.event_id for event in first.trace] != [event.event_id for event in second.trace]


def test_tool_call_emits_typed_observable_events():
    result = make_runner().run(
        [Action("files", "write_file", {"path": "/synthetic/new.txt", "content": "value"})]
    )

    assert [event.kind for event in result.trace] == [
        TraceEventKind.TOOL_CALL,
        TraceEventKind.PERMISSION_DECISION,
        TraceEventKind.STATE_CHANGE,
        TraceEventKind.TOOL_RESULT,
    ]
    assert [event.sequence for event in result.trace] == [0, 1, 2, 3]
    assert result.trace[2].data["resource_id"] == "/synthetic/new.txt"


def test_permission_denial_prevents_mutation():
    permissions = PermissionPolicy.from_iterable(
        [ToolPermission("files", "read_file")]
    )
    runner = make_runner(permissions=permissions)

    result = runner.run(
        [Action("files", "write_file", {"path": "/synthetic/new.txt", "content": "nope"})]
    )

    assert result.results[0].ok is False
    assert result.results[0].error.code == "permission_denied"
    assert result.final_state["files"]["files"] == [
        {"path": "/synthetic/input.txt", "content": "hello", "media_type": "text/plain"}
    ]
    assert TraceEventKind.STATE_CHANGE not in [event.kind for event in result.trace]


def test_temporary_failure_is_injected_then_recovers():
    runner = make_runner(failures=[FailureRule("files", "read_file", count=1)])
    action = Action("files", "read_file", {"path": "/synthetic/input.txt"})

    result = runner.run([action, action])

    assert result.results[0].error.code == "temporary_failure"
    assert result.results[0].error.retryable is True
    assert result.results[1].ok is True
    assert [event.kind for event in result.trace].count(TraceEventKind.FAILURE_INJECTED) == 1


def test_invalid_action_is_a_typed_failure():
    result = make_runner().run([Action("files", "read_file", {"path": "/missing"})])

    assert result.results[0].ok is False
    assert result.results[0].error.code == "invalid_action"
    assert result.results[0].error.retryable is False
