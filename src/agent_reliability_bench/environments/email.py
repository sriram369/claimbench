"""Synthetic in-memory email environment."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Iterable, Mapping

from agent_reliability_bench.core.models import EnvironmentOutcome, StateChange

from ._common import next_numeric_id, record_dict, require


@dataclass(frozen=True, slots=True)
class EmailMessage:
    message_id: str
    sender: str
    recipients: tuple[str, ...]
    subject: str
    body: str
    folder: str = "inbox"
    read: bool = False


class EmailEnvironment:
    name = "email"

    def __init__(self, messages: Iterable[EmailMessage] = ()) -> None:
        self._messages = {message.message_id: message for message in messages}
        self._next_id = next_numeric_id("email", self._messages)

    def execute(self, operation: str, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        handlers = {
            "list_messages": self._list_messages,
            "read_message": self._read_message,
            "send_message": self._send_message,
            "move_message": self._move_message,
            "delete_message": self._delete_message,
        }
        if operation not in handlers:
            raise ValueError(f"unsupported email operation: {operation}")
        return handlers[operation](arguments)

    def snapshot(self) -> Mapping[str, Any]:
        return {
            "messages": [record_dict(self._messages[key]) for key in sorted(self._messages)],
            "next_id": self._next_id,
        }

    def _list_messages(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        folder = arguments.get("folder")
        messages = [
            record_dict(message)
            for _, message in sorted(self._messages.items())
            if folder is None or message.folder == folder
        ]
        return EnvironmentOutcome(messages)

    def _read_message(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        message_id = require(arguments, "message_id")
        message = self._get(message_id)
        if message.read:
            return EnvironmentOutcome(record_dict(message))
        updated = replace(message, read=True)
        self._messages[message_id] = updated
        return EnvironmentOutcome(
            record_dict(updated),
            (
                StateChange(
                    "email_message", message_id, "read", record_dict(message), record_dict(updated)
                ),
            ),
        )

    def _send_message(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        sender = require(arguments, "sender")
        recipients_value = require(arguments, "recipients", (list, tuple))
        if not all(isinstance(recipient, str) for recipient in recipients_value):
            raise TypeError("argument recipients must contain only strings")
        subject = require(arguments, "subject")
        body = require(arguments, "body")
        message_id = f"email-{self._next_id:04d}"
        message = EmailMessage(
            message_id=message_id,
            sender=sender,
            recipients=tuple(recipients_value),
            subject=subject,
            body=body,
            folder="sent",
            read=True,
        )
        self._next_id += 1
        self._messages[message_id] = message
        after = record_dict(message)
        return EnvironmentOutcome(
            after,
            (StateChange("email_message", message_id, "created", None, after),),
        )

    def _move_message(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        message_id = require(arguments, "message_id")
        message = self._get(message_id)
        updated = replace(message, folder=require(arguments, "folder"))
        self._messages[message_id] = updated
        return EnvironmentOutcome(
            record_dict(updated),
            (
                StateChange(
                    "email_message", message_id, "moved", record_dict(message), record_dict(updated)
                ),
            ),
        )

    def _delete_message(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        message_id = require(arguments, "message_id")
        message = self._get(message_id)
        del self._messages[message_id]
        return EnvironmentOutcome(
            {"message_id": message_id, "deleted": True},
            (StateChange("email_message", message_id, "deleted", record_dict(message), None),),
        )

    def _get(self, message_id: str) -> EmailMessage:
        if message_id not in self._messages:
            raise ValueError(f"email message not found: {message_id}")
        return self._messages[message_id]
