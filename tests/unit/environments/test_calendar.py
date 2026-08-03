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
