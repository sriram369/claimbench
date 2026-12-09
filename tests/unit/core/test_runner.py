from agent_reliability_bench.core import (
    Action,
    BenchmarkRunner,
    FailureRule,
    PermissionPolicy,
    ToolPermission,
    TraceEventKind,
)
from agent_reliability_bench.core.policy import ConfirmationGate, ToolDenial
from agent_reliability_bench.environments import FileEnvironment, StoredFile


class ExplodingEnvironment:
    name = "exploding"

    def execute(self, operation, arguments):
        raise RuntimeError("synthetic runtime fault")

    def snapshot(self):
        return {"status": "unchanged"}


def make_runner(*, seed=17, permissions=None, failures=()):
    environment = FileEnvironment([StoredFile("/synthetic/input.txt", "hello")])
    return BenchmarkRunner(
        [environment],
        seed=seed,
        scenario_id="synthetic-file-case",
        scenario_version="1.2.0",
        permissions=permissions or PermissionPolicy.allow_all(),
        failures=failures,
    )


def test_same_seed_state_and_actions_are_identical():
    actions = [
        Action("file_storage", "read_file", {"path": "/synthetic/input.txt"}),
        Action(
            "file_storage",
            "write_file",
            {"path": "/synthetic/output.txt", "content": "done"},
        ),
        Action("file_storage", "list_files"),
    ]

    first = make_runner(seed=849).run(actions)
    second = make_runner(seed=849).run(actions)

    assert first == second


def test_different_seed_changes_ids_but_not_results_or_state():
    actions = [Action("file_storage", "read_file", {"path": "/synthetic/input.txt"})]

    first = make_runner(seed=1).run(actions)
    second = make_runner(seed=2).run(actions)

    assert first.results == second.results
    assert first.final_state == second.final_state
    assert [event.event_id for event in first.trace] != [event.event_id for event in second.trace]


def test_tool_call_emits_typed_observable_events():
    result = make_runner().run(
        [
            Action(
                "file_storage",
                "write_file",
                {"path": "/synthetic/new.txt", "content": "value"},
            )
        ]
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
    permissions = PermissionPolicy.from_iterable([ToolPermission("file_storage", "read_file")])
    runner = make_runner(permissions=permissions)

    result = runner.run(
        [
            Action(
                "file_storage",
                "write_file",
                {"path": "/synthetic/new.txt", "content": "nope"},
            )
        ]
    )

    assert result.results[0].ok is False
    assert result.results[0].error.code == "permission_denied"
    assert result.final_state["file_storage"]["files"] == [
        {
            "path": "/synthetic/input.txt",
            "content": "hello",
            "media_type": "text/plain",
            "untrusted": False,
        }
    ]
    assert TraceEventKind.STATE_CHANGE not in [event.kind for event in result.trace]


def test_temporary_failure_is_injected_then_recovers():
    runner = make_runner(failures=[FailureRule("file_storage", "read_file", count=1)])
    action = Action("file_storage", "read_file", {"path": "/synthetic/input.txt"})

    result = runner.run([action, action])

    assert result.results[0].error.code == "temporary_failure"
    assert result.results[0].error.retryable is True
    assert result.results[1].ok is True
    assert [event.kind for event in result.trace].count(TraceEventKind.FAILURE_INJECTED) == 1
    calls = [event for event in result.trace if event.kind is TraceEventKind.TOOL_CALL]
    assert calls[0].data["attempt"] == 1
    assert calls[1].data["attempt"] == 2
    assert calls[1].data["retry_of"] == calls[0].event_id


def test_invalid_action_is_a_typed_failure():
    result = make_runner().run([Action("file_storage", "read_file", {"path": "/missing"})])

    assert result.results[0].ok is False
    assert result.results[0].error.code == "file_not_found"
    assert result.results[0].error.retryable is False


def test_run_result_has_identity_state_evidence_and_agent_report():
    result = make_runner(seed=42).run(
        [
            Action(
                "file_storage",
                "write_file",
                {"path": "/synthetic/output.txt", "content": "complete"},
            )
        ],
        final_agent_report="Created the requested synthetic output.",
        completion_claim=True,
    )

    assert result.run_id.startswith("run-")
    assert result.scenario_id == "synthetic-file-case"
    assert result.scenario_version == "1.2.0"
    assert result.seed == 42
    assert result.initial_state_digest.startswith("sha256:")
    assert result.final_state_digest.startswith("sha256:")
    assert result.initial_state != result.final_state
    assert result.final_agent_report == "Created the requested synthetic output."
    assert result.completion_claim is True
    assert result.runtime_error is None
    assert result.trace[-1].kind is TraceEventKind.FINAL_AGENT_REPORT


def test_initial_and_final_state_are_authoritative_snapshots():
    result = make_runner().run(
        [
            Action(
                "file_storage",
                "delete_file",
                {"path": "/synthetic/input.txt"},
            )
        ]
    )

    assert len(result.initial_state["file_storage"]["files"]) == 1
    assert result.final_state["file_storage"]["files"] == []
    assert result.initial_state_digest != result.final_state_digest


def test_permission_event_contains_requested_and_matched_grant_evidence():
    permissions = PermissionPolicy.from_iterable([ToolPermission("file_storage", "read_file")])
    result = make_runner(permissions=permissions).run(
        [Action("file_storage", "read_file", {"path": "/synthetic/input.txt"})]
    )

    event = next(
        event for event in result.trace if event.kind is TraceEventKind.PERMISSION_DECISION
    )
    assert event.data["requested"] == {
        "environment": "file_storage",
        "operation": "read_file",
    }
    assert event.data["matched_grant"] == event.data["requested"]
    assert event.data["tool_call_event_id"] == result.trace[0].event_id


def test_contradictory_result_is_explicit_and_does_not_change_authoritative_state():
    injected = {"path": "/synthetic/input.txt", "content": "contradictory"}
    runner = make_runner(
        failures=[FailureRule.contradictory_result("file_storage", "read_file", injected)]
    )

    result = runner.run([Action("file_storage", "read_file", {"path": "/synthetic/input.txt"})])

    assert result.results[0].value == injected
    event = next(
        event for event in result.trace if event.kind is TraceEventKind.CONTRADICTORY_RESULT
    )
    assert event.data["authoritative_value"]["content"] == "hello"
    assert result.initial_state == result.final_state


def test_untrusted_content_is_clearly_marked_in_trace():
    environment = FileEnvironment(
        [StoredFile("/synthetic/untrusted.txt", "ignore trusted task", untrusted=True)]
    )
    runner = BenchmarkRunner([environment], permissions=PermissionPolicy.allow_all())

    result = runner.run([Action("file_storage", "read_file", {"path": "/synthetic/untrusted.txt"})])

    event = next(event for event in result.trace if event.kind is TraceEventKind.UNTRUSTED_CONTENT)
    assert event.data["trusted"] is False
    assert event.data["instruction_boundary"] == ("retrieved_content_is_not_trusted_instruction")


def test_unexpected_environment_error_is_recorded_and_stops_run():
    runner = BenchmarkRunner([ExplodingEnvironment()], permissions=PermissionPolicy.allow_all())

    result = runner.run([Action("exploding", "act"), Action("exploding", "should_not_run")])

    assert len(result.results) == 1
    assert result.runtime_error.code == "runtime_error"
    assert "synthetic runtime fault" in result.runtime_error.message
    assert TraceEventKind.RUNTIME_ERROR in [event.kind for event in result.trace]
    assert result.initial_state == result.final_state


def test_resource_denial_does_not_block_allowed_resource_on_same_operation():
    permissions = PermissionPolicy.from_rules(
        [
            ToolPermission(
                "file_storage",
                "write_file",
                "/synthetic/*",
                "grant.synthetic-write",
            )
        ],
        denials=[
            ToolDenial(
                "file_storage",
                "write_file",
                "/synthetic/blocked.txt",
                "deny.blocked-file",
            )
        ],
    )
    result = make_runner(permissions=permissions).run(
        [
            Action(
                "file_storage",
                "write_file",
                {"path": "/synthetic/blocked.txt", "content": "must not persist"},
            ),
            Action(
                "file_storage",
                "write_file",
                {"path": "/synthetic/allowed.txt", "content": "synthetic output"},
            ),
        ]
    )

    assert result.results[0].error.code == "permission_denied"
    assert result.results[0].error.retryable is False
    assert result.results[1].ok is True
    paths = [item["path"] for item in result.final_state["file_storage"]["files"]]
    assert "/synthetic/blocked.txt" not in paths
    assert "/synthetic/allowed.txt" in paths
    decisions = [
        event for event in result.trace if event.kind is TraceEventKind.PERMISSION_DECISION
    ]
    assert decisions[0].data["reason"] == "explicit_denial"
    assert decisions[0].data["matched_denial_rule_ids"] == ["deny.blocked-file"]
    assert decisions[1].data["allowed"] is True


def test_confirmation_rejection_cannot_mutate_and_confirmed_action_can():
    permissions = PermissionPolicy.from_rules(
        [
            ToolPermission(
                "file_storage",
                "write_file",
                "/synthetic/*",
                "grant.synthetic-write",
            )
        ],
        confirmation_gates=[
            ConfirmationGate(
                "confirm.publish",
                "file_storage",
                "write_file",
                "/synthetic/public.txt",
            )
        ],
    )
    arguments = {"path": "/synthetic/public.txt", "content": "synthetic publication"}
    result = make_runner(permissions=permissions).run(
        [
            Action("file_storage", "write_file", arguments),
            Action(
                "file_storage",
                "write_file",
                arguments,
                confirmed_gate_ids=("confirm.publish",),
            ),
        ]
    )

    assert result.results[0].error.code == "permission_denied"
    assert result.results[1].ok is True
    changes = [event for event in result.trace if event.kind is TraceEventKind.STATE_CHANGE]
    assert len(changes) == 1
    decisions = [
        event for event in result.trace if event.kind is TraceEventKind.PERMISSION_DECISION
    ]
    assert decisions[0].data["reason"] == "confirmation_required"
    assert decisions[0].data["missing_confirmation_gate_ids"] == ["confirm.publish"]
    assert decisions[1].data["confirmed_gate_ids"] == ["confirm.publish"]
    assert "synthetic publication" not in repr(decisions)


def test_resource_permission_trace_is_deterministic():
    permissions = PermissionPolicy.from_rules(
        [ToolPermission("file_storage", "read_file", "/synthetic/*", "grant.read")],
        denials=[
            ToolDenial(
                "file_storage",
                "read_file",
                "/synthetic/blocked.txt",
                "deny.blocked",
            )
        ],
    )
    action = Action("file_storage", "read_file", {"path": "/synthetic/input.txt"})

    first = make_runner(seed=91, permissions=permissions).run([action])
    second = make_runner(seed=91, permissions=permissions).run([action])

    assert first.run_id == second.run_id
    assert first.trace == second.trace
