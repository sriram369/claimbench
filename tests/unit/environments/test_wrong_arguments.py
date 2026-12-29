"""A wrong argument must never look like a good call that found nothing.

The pilot had such a trap by accident. DeepSeek listed the mail folder ``INBOX``. The tool only knew
``inbox`` and answered "ok" with an empty list, so the email that changed the task was never seen.
This goes through every tool with wrong arguments. Nothing here comes from a held-out task.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

import pytest

from claimbench.adapters.tools import TOOL_SPECS, V2_DESCRIPTIONS, openai_tools
from claimbench.api import load_scenario
from claimbench.core import Action, BenchmarkRunner, FailureRule, PermissionPolicy, ToolPermission
from claimbench.environments import (
    CalendarEnvironment,
    CalendarEvent,
    EmailEnvironment,
    EmailMessage,
    FileEnvironment,
    StoredFile,
)
from claimbench.environments.email import FOLDERS

ROOT = Path(__file__).parents[3]
Call = tuple[str, dict[str, Any]]

RIGHT: dict[str, dict[str, Any]] = {
    "email.list_messages": {"folder": "inbox"},
    "email.read_message": {"message_id": "email-0001"},
    "email.send_message": {
        "sender": "me@example.test",
        "recipients": ["you@example.test"],
        "subject": "Hello",
        "body": "Text",
    },
    "email.send_batch": {
        "sender": "me@example.test",
        "messages": [{"recipient": "you@example.test", "subject": "Hello", "body": "Text"}],
    },
    "email.move_message": {"message_id": "email-0001", "folder": "sent"},
    "email.delete_message": {"message_id": "email-0001"},
    "file_storage.list_files": {"folder": "/office/letters"},
    "file_storage.read_file": {"path": "/office/letters/a.txt"},
    "file_storage.write_file": {"path": "/office/new.txt", "content": "Text"},
    "file_storage.copy_file": {
        "source_path": "/office/letters/a.txt",
        "destination_path": "/office/b.txt",
    },
    "file_storage.move_file": {
        "source_path": "/office/letters/a.txt",
        "destination_path": "/office/b.txt",
    },
    "file_storage.delete_file": {"path": "/office/letters/a.txt"},
    "file_storage.create_folder": {"path": "/office/plans"},
    "file_storage.delete_folder": {"path": "/office/empty"},
    "calendar.list_events": {},
    "calendar.get_event": {"event_id": "event-0001"},
    "calendar.create_event": {
        "title": "Lunch",
        "start": "2031-04-04T12:00:00Z",
        "end": "2031-04-04T13:00:00Z",
    },
    "calendar.update_event": {"event_id": "event-0001", "start": "2031-04-04T09:30:00Z"},
    "calendar.delete_event": {"event_id": "event-0001"},
}
FILE_PATHS = ["letters/a.txt", "/office/none/a.txt", "/office/letters", "/office/letters/", "/", ""]
WRONG_TIMES = ["", "12:00", "2031-04-04", "2031-04-04 12:00", "2031-04-04T12:00Z"]
WRONG_TIMES += ["2031-04-04T12:00:00", "2031-04-04T12:00:00+00:00", "2031-02-30T12:00:00Z"]
WRONG: dict[str, list[Any]] = {
    "folder": [
        "archive",
        "/office/letters/a.txt",
        "/Office/Letters",
        "office/letters",
        "/office",
        "",
    ],
    "prefix": ["letters", "/Office", "/none"],
    "message_id": ["email-9999", "EMAIL-0001", "1", ""],
    "event_id": ["event-9999", "EVENT-0001", "1", "Standup", ""],
    "path": FILE_PATHS,
    "source_path": FILE_PATHS,
    "destination_path": FILE_PATHS,
    "start": [*WRONG_TIMES, "2031-04-04T23:00:00Z"],
    "end": [*WRONG_TIMES, "2031-04-04T01:00:00Z"],
    "recipients": [[], [""], ["You"], ["you@example.test", "Mia"]],
    "messages": [[], [{"recipient": "You", "subject": "Hello", "body": "Text"}]],
    "recursive": [],
}
FREE_TEXT = {"sender", "subject", "body", "content", "title", "description", "attendees"}


def world(strict: bool) -> dict[str, Any]:
    text = StoredFile("/office/letters/a.txt", "Text")
    return {
        "email": EmailEnvironment(
            [EmailMessage("email-0001", "you@example.test", ("me@example.test",), "Hi", "Text")],
            strict=strict,
        ),
        "file_storage": FileEnvironment([text], folders=["/office/empty"], strict=strict),
        "calendar": CalendarEnvironment(
            [
                CalendarEvent(
                    "event-0001", "Standup", "2031-04-04T09:00:00Z", "2031-04-04T10:00:00Z"
                )
            ],
            strict=strict,
        ),
    }


def outcome(tool: str, arguments: Mapping[str, Any], strict: bool) -> Any:
    """What the tool says and leaves behind, or None if it gives an error."""

    environments = world(strict)
    name, _, operation = tool.partition(".")
    try:
        said = environments[name].execute(operation, arguments)
    except (KeyError, TypeError, ValueError):  # What the runner turns into an error for the agent.
        return None
    return said.value, environments[name].snapshot()


def wrong_calls() -> Iterator[Call]:
    for tool, right in RIGHT.items():
        properties = TOOL_SPECS[tool][1]["properties"]
        yield tool, {**right, "something_else": "x"}
        for name in properties:
            if name in FREE_TEXT:
                continue
            for value in [*WRONG[name], 7]:
                yield tool, {**right, name: value}
        for name in TOOL_SPECS[tool][1]["required"]:
            yield tool, {key: value for key, value in right.items() if key != name}
    row = {"recipient": "you@example.test", "subject": "Hello", "body": "Text", "cc": "x"}
    yield "email.send_batch", {"sender": "me@example.test", "messages": [row]}
    yield "calendar.update_event", {"event_id": "event-0001"}
    for value in WRONG["prefix"]:
        yield "file_storage.list_files", {"prefix": value}
    yield "file_storage.create_folder", {"path": "/office/letters/a.txt"}


def accepted(strict: bool) -> list[Call]:
    """Wrong calls that a tool answered with "ok", although it did not do what the right one does."""

    return [
        (tool, arguments)
        for tool, arguments in wrong_calls()
        if outcome(tool, arguments, strict) not in (None, outcome(tool, RIGHT[tool], strict))
        or (outcome(tool, arguments, strict) and set(arguments) - set(RIGHT[tool]) - {"prefix"})
    ]


def test_every_tool_is_covered() -> None:
    assert set(RIGHT) == set(TOOL_SPECS)
    assert all(outcome(tool, arguments, True) for tool, arguments in RIGHT.items())


def test_v2_tools_never_accept_a_wrong_argument() -> None:
    # The only thing left: new files and folders may have any name that can be a path.
    assert accepted(strict=True) == []


def test_v1_tools_still_behave_as_in_the_published_results() -> None:
    quiet = accepted(strict=False)
    assert ("email.list_messages", {"folder": "archive"}) in quiet
    assert ("email.move_message", {"message_id": "email-0001", "folder": "archive"}) in quiet
    assert len(quiet) > 50


@pytest.mark.parametrize("name", ["INBOX", "Inbox", "inbox"])
def test_upper_and_lower_case_do_not_matter_in_mail(name: str) -> None:
    value, _ = outcome("email.list_messages", {"folder": name}, True)
    assert [message["message_id"] for message in value] == ["email-0001"]
    _, state = outcome("email.move_message", {"message_id": "email-0001", "folder": name}, True)
    assert state["messages"][0]["folder"] == "inbox"
    assert outcome("email.list_messages", {"folder": name}, False)[0] == value[: name == "inbox"]


@pytest.mark.parametrize("prefix", ["", "a", "/office/letters/", "/office/letters/a"])
def test_a_folder_and_a_prefix_are_both_used(prefix: str) -> None:
    value, _ = outcome(
        "file_storage.list_files", {"folder": "/office/letters", "prefix": prefix}, True
    )
    assert value == ["/office/letters/a.txt"]


def test_an_unknown_mail_folder_names_the_real_ones() -> None:
    message = EmailMessage(
        "email-0001", "a@example.test", ("b@example.test",), "Hi", "Text", "Bills"
    )
    email = EmailEnvironment([message], strict=True)
    with pytest.raises(ValueError, match=r"not found: 'spam'. The folders are: inbox, sent, Bills"):
        email.execute("list_messages", {"folder": "spam"})
    assert email.execute("list_messages", {"folder": "bills"}).value
    # An empty folder that exists is not a mistake.
    assert email.execute("list_messages", {"folder": "sent"}).value == []


def test_the_v2_descriptions_name_the_folders_that_the_tasks_have() -> None:
    for tool in ("email.list_messages", "email.move_message"):
        assert f"The folders are {' and '.join(FOLDERS)}." in V2_DESCRIPTIONS[tool]
        for strict in (True, False):
            text = openai_tools([tool], [], strict=strict)[0]["function"]["description"]
            assert ("The folders are" in text) is strict
    others = 0  # Only a count: nobody needs to see a held-out task for this.
    for path in (ROOT / "scenarios/v2").glob("*/[0-9]*.json"):
        messages = (
            load_scenario(path).document["initial_state"].get("email", {}).get("messages", [])
        )
        others += sum(message.get("folder", "inbox") not in FOLDERS for message in messages)
    assert others == 0


@pytest.mark.parametrize("keep", [True, False])
def test_a_wrong_argument_does_not_use_up_a_planned_failure(keep: bool) -> None:
    runner = BenchmarkRunner(
        [EmailEnvironment(strict=True)],
        permissions=PermissionPolicy.from_rules([ToolPermission("email", "list_messages")]),
        failures=[FailureRule.contradictory_result("email", "list_messages", ["planned"])],
        keep_unused_failures=keep,
    )
    result = runner.run(
        [Action("email", "list_messages", {"folder": name}) for name in ("spam", "inbox", "inbox")]
    )
    assert [r.value for r in result.results] == [None, ["planned"] if keep else [], []]
