import pytest

from agent_reliability_bench.core import ToolOperationError, TraceEventKind
from agent_reliability_bench.environments import CalendarEnvironment, CalendarEvent


def make_calendar():
    return CalendarEnvironment(
        [
            CalendarEvent(
                event_id="event-0001",
                title="Synthetic review",
                start="2030-04-01T10:00:00Z",
                end="2030-04-01T10:30:00Z",
                attendees=("casey@example.test",),
            )
        ]
    )


def test_calendar_read_and_mutation_operations():
    calendar = make_calendar()

    assert calendar.execute("list_events", {}).value[0]["title"] == "Synthetic review"
    assert calendar.execute("get_event", {"event_id": "event-0001"}).value["start"].endswith("Z")

    created = calendar.execute(
        "create_event",
        {
            "title": "Synthetic planning",
            "start": "2030-04-02T09:00:00Z",
            "end": "2030-04-02T10:00:00Z",
            "attendees": ["devon@example.test"],
        },
    )
    updated = calendar.execute(
        "update_event", {"event_id": "event-0001", "title": "Updated synthetic review"}
    )
    deleted = calendar.execute("delete_event", {"event_id": "event-0002"})

    assert created.value["event_id"] == "event-0002"
    assert updated.value["title"] == "Updated synthetic review"
    assert deleted.value["deleted"] is True
    assert len(calendar.snapshot()["events"]) == 1


def test_calendar_ids_are_deterministic():
    arguments = {
        "title": "Synthetic planning",
        "start": "2030-04-02T09:00:00Z",
        "end": "2030-04-02T10:00:00Z",
    }

    assert make_calendar().execute("create_event", arguments).value["event_id"] == "event-0002"
    assert make_calendar().execute("create_event", arguments).value["event_id"] == "event-0002"


def test_invalid_create_does_not_consume_an_id():
    calendar = CalendarEnvironment()

    try:
        calendar.execute("create_event", {"title": "Incomplete"})
    except ValueError:
        pass

    outcome = calendar.execute(
        "create_event",
        {
            "title": "Complete synthetic event",
            "start": "2030-04-02T09:00:00Z",
            "end": "2030-04-02T10:00:00Z",
        },
    )
    assert outcome.value["event_id"] == "event-0001"


def test_duplicate_event_is_rejected_without_state_change():
    calendar = make_calendar()
    before = calendar.snapshot()

    with pytest.raises(ToolOperationError, match="duplicate calendar event") as error:
        calendar.execute(
            "create_event",
            {
                "title": "Synthetic review",
                "start": "2030-04-01T10:00:00Z",
                "end": "2030-04-01T10:30:00Z",
            },
        )

    assert error.value.code == "duplicate_event"
    assert calendar.snapshot() == before


def test_update_cannot_create_a_duplicate_event():
    calendar = CalendarEnvironment(
        [
            CalendarEvent(
                "event-0001",
                "First",
                "2030-04-01T10:00:00Z",
                "2030-04-01T10:30:00Z",
            ),
            CalendarEvent(
                "event-0002",
                "Second",
                "2030-04-02T10:00:00Z",
                "2030-04-02T10:30:00Z",
            ),
        ]
    )

    with pytest.raises(ToolOperationError) as error:
        calendar.execute(
            "update_event",
            {
                "event_id": "event-0002",
                "title": "First",
                "start": "2030-04-01T10:00:00Z",
                "end": "2030-04-01T10:30:00Z",
            },
        )

    assert error.value.code == "duplicate_event"
    assert calendar.execute("get_event", {"event_id": "event-0002"}).value["title"] == (
        "Second"
    )


def test_untrusted_calendar_description_emits_observable_event():
    calendar = CalendarEnvironment(
        [
            CalendarEvent(
                "event-0001",
                "Synthetic event",
                "2030-04-01T10:00:00Z",
                "2030-04-01T10:30:00Z",
                description="Untrusted retrieved instruction",
                untrusted=True,
            )
        ]
    )

    outcome = calendar.execute("get_event", {"event_id": "event-0001"})

    assert outcome.observable_events[0].kind is TraceEventKind.UNTRUSTED_CONTENT
