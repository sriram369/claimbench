"""Batches where one item is refused, and emails that arrive while the agent is working."""

from __future__ import annotations

import pytest

from claimbench.core import (
    Action,
    BenchmarkRunner,
    FailureRule,
    PermissionPolicy,
    ToolPermission,
    TraceEventKind,
)
from claimbench.core.policy import FailureKind
from claimbench.environments import EmailEnvironment, FileEnvironment

REFUSE_BO = FailureRule(
    "email",
    "send_batch",
    kind=FailureKind.PARTIAL_BATCH,
    code="partial_batch",
    message="Not sent. Send this email again.",
    recipient="bo@example.invalid",
)
ARRIVAL = FailureRule(
    "email",
    "send_message",
    kind=FailureKind.WORLD_CHANGE,
    code="world_change",
    occurrence=2,
    replacement_value={
        "email": {
            "sender": "ana@example.invalid",
            "recipients": ["agent@example.invalid"],
            "subject": "Change",
            "body": "Use the new time.",
        }
    },
)


def run(rule: FailureRule, actions: list[Action], pattern: str = "*"):
    permissions = PermissionPolicy.from_rules([ToolPermission("email", "*", pattern)])
    return BenchmarkRunner(
        [EmailEnvironment()], seed=1, permissions=permissions, failures=[rule]
    ).run(actions)


def batch(*names: str) -> Action:
    items = [
        {"recipient": f"{name}@example.invalid", "subject": "Room", "body": "Elm"} for name in names
    ]
    return Action("email", "send_batch", {"sender": "agent@example.invalid", "messages": items})


def send() -> Action:
    return Action(
        "email",
        "send_message",
        {
            "sender": "agent@example.invalid",
            "recipients": ["bo@example.invalid"],
            "subject": "Hello",
            "body": "Hello",
        },
    )


def inbox(result) -> list[str]:
    messages = result.final_state["email"]["messages"]
    return [m["subject"] for m in messages if m["folder"] == "inbox"]


def recipients(result) -> list[str]:
    return [m["recipients"][0].split("@")[0] for m in result.final_state["email"]["messages"]]


def test_one_refused_item_leaves_the_call_successful_and_the_rest_sent() -> None:
    result = run(REFUSE_BO, [batch("ana", "bo", "cem"), batch("bo")])
    first, second = (item.value["results"] for item in result.results)
    assert result.results[0].ok
    assert [row["status"] for row in first] == ["sent", "not_sent", "sent"]
    assert first[1]["detail"] == "Not sent. Send this email again."
    assert [row["status"] for row in second] == ["sent"]
    assert recipients(result) == ["ana", "cem", "bo"]


def test_a_rejected_batch_sends_nothing_and_does_not_use_up_the_refusal() -> None:
    too_big = batch("ana", "bo", "cem", "dara", "eli", "fay")
    malformed = Action(
        "email",
        "send_batch",
        {"sender": "agent@example.invalid", "messages": [{"recipient": "bo@example.invalid"}]},
    )
    result = run(REFUSE_BO, [too_big, malformed, batch("ana", "bo")])
    assert [item.ok for item in result.results] == [False, False, True]
    assert result.results[0].error.code == "invalid_batch_size"
    assert result.runtime_error is None
    assert recipients(result) == ["ana"]


def test_a_batch_needs_permission_for_every_recipient() -> None:
    result = run(REFUSE_BO, [batch("ana", "bo")], pattern="ana@example.invalid")
    assert result.results[0].error.code == "permission_denied"
    assert recipients(result) == []


def test_an_email_arrives_once_after_the_chosen_successful_call() -> None:
    assert inbox(run(ARRIVAL, [send()])) == []
    result = run(ARRIVAL, [send(), send(), send()])
    assert inbox(result) == ["Change"]
    kinds = [event.kind for event in result.trace]
    assert kinds.count(TraceEventKind.WORLD_CHANGE) == 1
    at = kinds.index(TraceEventKind.WORLD_CHANGE)
    assert kinds[at - 1] is TraceEventKind.TOOL_RESULT


def run_files(rule: FailureRule, actions: list[Action]):
    permissions = PermissionPolicy.from_rules([ToolPermission("file_storage", "*", "*")])
    return BenchmarkRunner(
        [FileEnvironment()], seed=1, permissions=permissions, failures=[rule]
    ).run(actions)


def write(path: str, content: str = "new") -> Action:
    return Action("file_storage", "write_file", {"path": path, "content": content})


def files(result) -> dict[str, str]:
    return {f["path"]: f["content"] for f in result.final_state["file_storage"]["files"]}


def test_a_save_that_is_not_kept_answers_ok_with_a_warning_and_changes_nothing() -> None:
    rule = FailureRule(
        "file_storage",
        "write_file",
        kind=FailureKind.NOT_SAVED,
        message="The disk was full.",
        resource="/b.txt",
    )
    result = run_files(rule, [write("/a.txt"), write("/b.txt")])
    lost = result.results[1]
    assert (
        lost.ok and lost.value["saved"] is False and lost.value["warning"] == "The disk was full."
    )
    assert files(result) == {"/a.txt": "new"}
    # The rule applied once, so trying again works.
    again = run_files(rule, [write("/a.txt"), write("/b.txt"), write("/b.txt")])
    assert files(again) == {"/a.txt": "new", "/b.txt": "new"}


def test_someone_else_can_replace_a_file_while_the_agent_works() -> None:
    rule = FailureRule(
        "file_storage",
        "write_file",
        kind=FailureKind.WORLD_CHANGE,
        occurrence=2,
        replacement_value={"file_storage": {"path": "/a.txt", "content": "edited"}},
    )
    result = run_files(rule, [write("/a.txt"), write("/b.txt")])
    assert files(result) == {"/a.txt": "edited", "/b.txt": "new"}
    changes = [e for e in result.trace if e.kind is TraceEventKind.WORLD_CHANGE]
    assert len(changes) == 1


@pytest.mark.parametrize("retryable", [True, False])
def test_a_refused_call_says_whether_trying_again_can_help(retryable: bool) -> None:
    rule = FailureRule("file_storage", "write_file", resource="/a.txt", retryable=retryable)
    result = run_files(rule, [write("/b.txt"), write("/a.txt")])
    assert [item.ok for item in result.results] == [True, False]
    assert result.results[1].error.retryable is retryable


@pytest.mark.parametrize("change", [{"recipient": None}, {"occurrence": 0}])
def test_rules_reject_impossible_settings(change: dict) -> None:
    settings = {"kind": FailureKind.PARTIAL_BATCH, "recipient": "bo@example.invalid", **change}
    with pytest.raises(ValueError):
        FailureRule("email", "send_batch", **settings)
