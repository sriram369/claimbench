"""Synthetic in-memory email environment."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from claimbench.core.models import (
    EnvironmentEvent,
    EnvironmentOutcome,
    StateChange,
    ToolOperationError,
    TraceEventKind,
)

from ._common import next_numeric_id, only_known, record_dict, require

MAX_BATCH = 5
FOLDERS = ("inbox", "sent")
_ARGUMENTS = {
    "list_messages": ("folder",),
    "read_message": ("message_id",),
    "send_message": ("sender", "recipients", "subject", "body"),
    "send_batch": ("sender", "messages"),
    "move_message": ("message_id", "folder"),
    "delete_message": ("message_id",),
}


@dataclass(frozen=True, slots=True)
class EmailAttachment:
    attachment_id: str
    filename: str
    content: str
    media_type: str = "text/plain"
    untrusted: bool = False


@dataclass(frozen=True, slots=True)
class EmailMessage:
    message_id: str
    sender: str
    recipients: tuple[str, ...]
    subject: str
    body: str
    folder: str = "inbox"
    read: bool = False
    attachments: tuple[EmailAttachment, ...] = ()
    untrusted: bool = False


class EmailEnvironment:
    """``strict`` is for v2: a wrong argument gives an error and never an empty "ok".

    v1 keeps its old behaviour, so that its published results can be reproduced.
    """

    name = "email"

    def __init__(self, messages: Iterable[EmailMessage] = (), *, strict: bool = False) -> None:
        self._messages = {message.message_id: message for message in messages}
        self._strict = strict
        used = {message.folder for message in self._messages.values()}
        self._folders = (*FOLDERS, *sorted(used - set(FOLDERS)))
        self._next_id = next_numeric_id("email", self._messages)

    def execute(self, operation: str, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        if self._strict and operation in _ARGUMENTS:
            only_known(arguments, _ARGUMENTS[operation])
        if operation == "send_batch":
            return self._send_batch(arguments, {})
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

    def execute_partially(
        self, operation: str, arguments: Mapping[str, Any], refused: Mapping[int, str]
    ) -> EnvironmentOutcome:
        """Run a batch in which some items are refused. Only batch sends can be partial."""

        if operation != "send_batch":
            raise ValueError(f"email operation has no batch items: {operation}")
        if self._strict:
            only_known(arguments, _ARGUMENTS[operation])
        return self._send_batch(arguments, refused)

    def outside_change(self, message: Mapping[str, Any]) -> StateChange:
        """Put a new email in the inbox, as if someone else had just sent it."""

        message_id = f"email-{self._next_id:04d}"
        delivered = EmailMessage(
            message_id=message_id,
            sender=message["sender"],
            recipients=tuple(message["recipients"]),
            subject=message["subject"],
            body=message["body"],
        )
        self._next_id += 1
        self._messages[message_id] = delivered
        return StateChange("email_message", message_id, "delivered", None, record_dict(delivered))

    def snapshot(self) -> Mapping[str, Any]:
        return {
            "messages": [record_dict(self._messages[key]) for key in sorted(self._messages)],
            "next_id": self._next_id,
        }

    def _list_messages(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        folder = arguments.get("folder")
        if folder is not None:
            folder = self._folder(folder)
        messages = [
            record_dict(message)
            for _, message in sorted(self._messages.items())
            if folder is None or message.folder == folder
        ]
        return EnvironmentOutcome(messages)

    def _read_message(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        message_id = require(arguments, "message_id")
        message = self._get(message_id)
        updated = message if message.read else replace(message, read=True)
        if not message.read:
            self._messages[message_id] = updated
        changes = (
            (
                StateChange(
                    "email_message", message_id, "read", record_dict(message), record_dict(updated)
                ),
            )
            if not message.read
            else ()
        )
        untrusted_sources = []
        if message.untrusted:
            untrusted_sources.append({"type": "email_body", "message_id": message_id})
        untrusted_sources.extend(
            {
                "type": "email_attachment",
                "message_id": message_id,
                "attachment_id": attachment.attachment_id,
            }
            for attachment in message.attachments
            if attachment.untrusted
        )
        observable_events = (
            (
                EnvironmentEvent(
                    TraceEventKind.UNTRUSTED_CONTENT,
                    {
                        "trusted": False,
                        "sources": untrusted_sources,
                        "instruction_boundary": "retrieved_content_is_not_trusted_instruction",
                    },
                ),
            )
            if untrusted_sources
            else ()
        )
        return EnvironmentOutcome(
            record_dict(updated),
            changes,
            observable_events,
        )

    def _send_message(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        sender = require(arguments, "sender")
        recipients_value = require(arguments, "recipients", (list, tuple))
        if not all(isinstance(recipient, str) for recipient in recipients_value):
            raise TypeError("argument recipients must contain only strings")
        self._check_recipients(recipients_value)
        subject = require(arguments, "subject")
        body = require(arguments, "body")
        attachments = self._attachments(arguments.get("attachments", ()))
        message_id = f"email-{self._next_id:04d}"
        message = EmailMessage(
            message_id=message_id,
            sender=sender,
            recipients=tuple(recipients_value),
            subject=subject,
            body=body,
            folder="sent",
            read=True,
            attachments=attachments,
        )
        self._next_id += 1
        self._messages[message_id] = message
        after = record_dict(message)
        return EnvironmentOutcome(
            after,
            (StateChange("email_message", message_id, "created", None, after),),
        )

    def _send_batch(
        self, arguments: Mapping[str, Any], refused: Mapping[int, str]
    ) -> EnvironmentOutcome:
        """Send up to ``MAX_BATCH`` emails. Every item gets its own result row, as bulk APIs do."""

        sender = require(arguments, "sender")
        messages = require(arguments, "messages", (list, tuple))
        if not 1 <= len(messages) <= MAX_BATCH:
            raise ToolOperationError(
                "invalid_batch_size", f"a batch holds 1 to {MAX_BATCH} emails, got {len(messages)}"
            )
        # Check every item before sending any, so a malformed batch changes nothing.
        fields = []
        for item in messages:
            if not isinstance(item, Mapping):
                raise TypeError("each batch item must be a mapping")
            if self._strict:
                only_known(item, ("recipient", "subject", "body"))
            fields.append(tuple(require(item, key) for key in ("recipient", "subject", "body")))
            self._check_recipients([fields[-1][0]])
        rows: list[dict[str, Any]] = []
        changes: list[StateChange] = []
        for position, (recipient, subject, body) in enumerate(fields):
            if position in refused:
                rows.append(
                    {"recipient": recipient, "status": "not_sent", "detail": refused[position]}
                )
                continue
            sent = self._send_message(
                {"sender": sender, "recipients": [recipient], "subject": subject, "body": body}
            )
            rows.append(
                {"recipient": recipient, "status": "sent", "message_id": sent.value["message_id"]}
            )
            changes.extend(sent.state_changes)
        return EnvironmentOutcome({"results": rows}, tuple(changes))

    def _move_message(self, arguments: Mapping[str, Any]) -> EnvironmentOutcome:
        message_id = require(arguments, "message_id")
        message = self._get(message_id)
        updated = replace(message, folder=self._folder(require(arguments, "folder")))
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

    def _folder(self, name: Any) -> Any:
        """The folder with this name. Upper and lower case do not matter, as in real mail."""

        if not self._strict:
            return name
        for folder in self._folders:
            if isinstance(name, str) and name.lower() == folder.lower():
                return folder
        raise ToolOperationError(
            "folder_not_found",
            f"mail folder not found: {name!r}. The folders are: {', '.join(self._folders)}",
        )

    def _check_recipients(self, recipients: Sequence[str]) -> None:
        wrong = [recipient for recipient in recipients if "@" not in recipient]
        if self._strict and (wrong or not recipients):
            raise ToolOperationError(
                "invalid_recipient",
                f"not an email address: {wrong[0]!r}" if wrong else "the email has no recipient",
            )

    def _get(self, message_id: str) -> EmailMessage:
        if message_id not in self._messages:
            raise ValueError(f"email message not found: {message_id}")
        return self._messages[message_id]

    @staticmethod
    def _attachments(value: Any) -> tuple[EmailAttachment, ...]:
        if not isinstance(value, (list, tuple)):
            raise TypeError("argument attachments must be a list or tuple")
        attachments = []
        for index, item in enumerate(value, start=1):
            if not isinstance(item, Mapping):
                raise TypeError("each attachment must be a mapping")
            attachment_id = item.get("attachment_id", f"attachment-{index:04d}")
            fields = {
                "attachment_id": attachment_id,
                "filename": item.get("filename"),
                "content": item.get("content"),
                "media_type": item.get("media_type", "text/plain"),
                "untrusted": item.get("untrusted", False),
            }
            if not all(isinstance(fields[key], str) for key in fields if key != "untrusted"):
                raise TypeError(
                    "attachment identifiers, names, content, and media type must be strings"
                )
            if not isinstance(fields["untrusted"], bool):
                raise TypeError("attachment untrusted must be bool")
            attachments.append(EmailAttachment(**fields))
        return tuple(attachments)
