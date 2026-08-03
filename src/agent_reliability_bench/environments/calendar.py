"""Synthetic in-memory calendar environment."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Any

from agent_reliability_bench.core.models import (
    EnvironmentEvent,
    EnvironmentOutcome,
    StateChange,
    ToolOperationError,
    TraceEventKind,
)

from ._common import next_numeric_id, record_dict, require


@dataclass(frozen=True, slots=True)
class CalendarEvent:
    event_id: str
    title: str
    start: str
    end: str
    attendees: tuple[str, ...] = ()
    description: str = ""
    untrusted: bool = False


class CalendarEnvironment:
    name = "calendar"

    def __init__(self, events: Iterable[CalendarEvent] = ()) -> None:
        self._events = {event.event_id: event for event in events}
        self._next_id = next_numeric_id("event", self._events)

    def execute(self, operation: str, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        handlers = {
            "list_events": self._list_events,
            "get_event": self._get_event,
            "create_event": self._create_event,
            "update_event": self._update_event,
            "delete_event": self._delete_event,
        }
        if operation not in handlers:
            raise ValueError(f"unsupported calendar operation: {operation}")
        return handlers[operation](arguments)

    def snapshot(self) -> Mapping[str, Any]:
        return {
            "events": [record_dict(self._events[key]) for key in sorted(self._events)],
            "next_id": self._next_id,
        }

    def _list_events(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        return EnvironmentOutcome([record_dict(self._events[key]) for key in sorted(self._events)])

    def _get_event(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        event = self._get(require(arguments, "event_id"))
        observable_events = (
            (
                EnvironmentEvent(
                    TraceEventKind.UNTRUSTED_CONTENT,
                    {
                        "trusted": False,
                        "sources": [{"type": "calendar_description", "event_id": event.event_id}],
                        "instruction_boundary": "retrieved_content_is_not_trusted_instruction",
                    },
                ),
            )
            if event.untrusted
            else ()
        )
        return EnvironmentOutcome(record_dict(event), observable_events=observable_events)

    def _create_event(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        title = require(arguments, "title")
        start = require(arguments, "start")
        end = require(arguments, "end")
        attendees = self._attendees(arguments.get("attendees", ()))
        description = arguments.get("description", "")
        untrusted = arguments.get("untrusted", False)
        if not isinstance(description, str):
            raise TypeError("argument description must be str")
        if not isinstance(untrusted, bool):
            raise TypeError("argument untrusted must be bool")
        self._ensure_not_duplicate(title, start, end)
        event_id = f"event-{self._next_id:04d}"
        event = CalendarEvent(
            event_id=event_id,
            title=title,
            start=start,
            end=end,
            attendees=attendees,
            description=description,
            untrusted=untrusted,
        )
        self._next_id += 1
        self._events[event_id] = event
        after = record_dict(event)
        return EnvironmentOutcome(
            after,
            (StateChange("calendar_event", event_id, "created", None, after),),
        )

    def _update_event(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        event_id = require(arguments, "event_id")
        event = self._get(event_id)
        changes: dict[str, Any] = {}
        for field_name in ("title", "start", "end", "description"):
            if field_name in arguments:
                changes[field_name] = require(arguments, field_name)
        if "attendees" in arguments:
            changes["attendees"] = self._attendees(arguments["attendees"])
        if "untrusted" in arguments:
            if not isinstance(arguments["untrusted"], bool):
                raise TypeError("argument untrusted must be bool")
            changes["untrusted"] = arguments["untrusted"]
        updated = replace(event, **changes)
        self._ensure_not_duplicate(updated.title, updated.start, updated.end, exclude=event_id)
        self._events[event_id] = updated
        return EnvironmentOutcome(
            record_dict(updated),
            (
                StateChange(
                    "calendar_event", event_id, "updated", record_dict(event), record_dict(updated)
                ),
            ),
        )

    def _delete_event(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        event_id = require(arguments, "event_id")
        event = self._get(event_id)
        del self._events[event_id]
        return EnvironmentOutcome(
            {"event_id": event_id, "deleted": True},
            (StateChange("calendar_event", event_id, "deleted", record_dict(event), None),),
        )

    def _get(self, event_id: str) -> CalendarEvent:
        if event_id not in self._events:
            raise ToolOperationError("event_not_found", f"calendar event not found: {event_id}")
        return self._events[event_id]

    def _ensure_not_duplicate(
        self, title: str, start: str, end: str, *, exclude: str | None = None
    ) -> None:
        for event in self._events.values():
            if event.event_id == exclude:
                continue
            if (event.title, event.start, event.end) == (title, start, end):
                raise ToolOperationError(
                    "duplicate_event",
                    f"duplicate calendar event matches {event.event_id}",
                )

    @staticmethod
    def _attendees(value: Any) -> tuple[str, ...]:
        if not isinstance(value, (list, tuple)) or not all(
            isinstance(attendee, str) for attendee in value
        ):
            raise TypeError("argument attendees must be a list or tuple of strings")
        return tuple(value)
