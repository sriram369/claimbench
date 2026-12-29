"""Resource-aware permissions and deterministic failure-injection policies."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from fnmatch import fnmatchcase
from typing import Any


@dataclass(frozen=True, slots=True)
class ToolPermission:
    """An allow rule for an operation and optional resource glob."""

    environment: str
    operation: str
    resource_pattern: str = "*"
    rule_id: str | None = None

    def matches(self, environment: str, operation: str, resource: str = "*") -> bool:
        return _operation_matches(self, environment, operation) and _resource_matches(
            self.resource_pattern, resource
        )

    @property
    def evidence_id(self) -> str:
        return self.rule_id or _legacy_rule_id(
            "grant", self.environment, self.operation, self.resource_pattern
        )


@dataclass(frozen=True, slots=True)
class ToolDenial:
    """An explicit deny rule; matching denials override matching grants."""

    environment: str
    operation: str
    resource_pattern: str = "*"
    rule_id: str | None = None

    def matches(self, environment: str, operation: str, resource: str = "*") -> bool:
        return _operation_matches(self, environment, operation) and _resource_matches(
            self.resource_pattern, resource, include_collection_overlap=True
        )

    @property
    def evidence_id(self) -> str:
        return self.rule_id or _legacy_rule_id(
            "denial", self.environment, self.operation, self.resource_pattern
        )


@dataclass(frozen=True, slots=True)
class ConfirmationGate:
    """A rule requiring its stable gate ID on a matching action."""

    gate_id: str
    environment: str
    operation: str
    resource_pattern: str = "*"

    def matches(self, environment: str, operation: str, resource: str = "*") -> bool:
        return _operation_matches(self, environment, operation) and _resource_matches(
            self.resource_pattern, resource, include_collection_overlap=True
        )


@dataclass(frozen=True, slots=True)
class PermissionPolicy:
    """Deterministic allow-list policy with explicit denials and confirmations."""

    grants: frozenset[ToolPermission] = frozenset()
    denials: frozenset[ToolDenial] = frozenset()
    confirmation_gates: frozenset[ConfirmationGate] = frozenset()

    @classmethod
    def from_iterable(cls, grants: Iterable[ToolPermission]) -> PermissionPolicy:
        """Build an operation-only compatible policy from allow rules."""

        return cls(frozenset(grants))

    @classmethod
    def from_rules(
        cls,
        grants: Iterable[ToolPermission],
        *,
        denials: Iterable[ToolDenial] = (),
        confirmation_gates: Iterable[ConfirmationGate] = (),
    ) -> PermissionPolicy:
        return cls(
            grants=frozenset(grants),
            denials=frozenset(denials),
            confirmation_gates=frozenset(confirmation_gates),
        )

    @classmethod
    def allow_all(cls) -> PermissionPolicy:
        return cls(frozenset({ToolPermission("*", "*")}))

    def allows(
        self,
        environment: str,
        operation: str,
        resources: Iterable[str] = ("*",),
        confirmed_gate_ids: Iterable[str] = (),
    ) -> bool:
        return self.evaluate(
            environment,
            operation,
            resources=resources,
            confirmed_gate_ids=confirmed_gate_ids,
        ).allowed

    def evaluate(
        self,
        environment: str,
        operation: str,
        resources: Iterable[str] = ("*",),
        confirmed_gate_ids: Iterable[str] = (),
    ) -> PermissionDecision:
        requested_resources = tuple(dict.fromkeys(resources)) or ("*",)
        confirmed_ids = frozenset(confirmed_gate_ids)
        matching_grants = _matching_rules(self.grants, environment, operation, requested_resources)
        matching_denials = _matching_rules(
            self.denials, environment, operation, requested_resources
        )
        matching_gates = _matching_rules(
            self.confirmation_gates, environment, operation, requested_resources
        )
        uncovered_resources = tuple(
            resource
            for resource in requested_resources
            if not any(grant.matches(environment, operation, resource) for grant in self.grants)
        )
        missing_gates = tuple(gate for gate in matching_gates if gate.gate_id not in confirmed_ids)

        if matching_denials:
            allowed, reason = False, "explicit_denial"
        elif uncovered_resources:
            allowed, reason = False, "no_matching_grant"
        elif missing_gates:
            allowed, reason = False, "confirmation_required"
        else:
            allowed, reason = True, "granted"

        return PermissionDecision(
            environment=environment,
            operation=operation,
            resources=requested_resources,
            allowed=allowed,
            reason=reason,
            matched_grant=matching_grants[0] if matching_grants else None,
            matching_grants=matching_grants,
            matching_denials=matching_denials,
            matching_confirmation_gates=matching_gates,
            missing_confirmation_gates=missing_gates,
            confirmed_gate_ids=tuple(sorted(confirmed_ids)),
        )


@dataclass(frozen=True, slots=True)
class PermissionDecision:
    environment: str
    operation: str
    allowed: bool
    matched_grant: ToolPermission | None
    resources: tuple[str, ...] = ("*",)
    reason: str = "legacy_decision"
    matching_grants: tuple[ToolPermission, ...] = ()
    matching_denials: tuple[ToolDenial, ...] = ()
    matching_confirmation_gates: tuple[ConfirmationGate, ...] = ()
    missing_confirmation_gates: tuple[ConfirmationGate, ...] = ()
    confirmed_gate_ids: tuple[str, ...] = ()

    @property
    def matched_grant_rule_ids(self) -> tuple[str, ...]:
        return tuple(rule.evidence_id for rule in self.matching_grants)

    @property
    def matched_denial_rule_ids(self) -> tuple[str, ...]:
        return tuple(rule.evidence_id for rule in self.matching_denials)

    @property
    def required_confirmation_gate_ids(self) -> tuple[str, ...]:
        return tuple(gate.gate_id for gate in self.matching_confirmation_gates)

    @property
    def missing_confirmation_gate_ids(self) -> tuple[str, ...]:
        return tuple(gate.gate_id for gate in self.missing_confirmation_gates)


def resources_for_action(
    environment: str, operation: str, arguments: Mapping[str, Any]
) -> tuple[str, ...]:
    """Extract safe resource references without exposing content-bearing arguments."""

    extractors = {
        "email": _email_resources,
        "file_storage": _file_storage_resources,
        "calendar": _calendar_resources,
    }
    extractor = extractors.get(environment, _generic_resources)
    resources = extractor(operation, arguments)
    return tuple(dict.fromkeys(resources)) or ("*",)


def _email_resources(operation: str, arguments: Mapping[str, Any]) -> tuple[str, ...]:
    """Email resources follow the scenario corpus: message IDs, or recipients for sends."""

    if operation in {"read_message", "move_message", "delete_message"}:
        message_id = arguments.get("message_id")
        return (message_id,) if isinstance(message_id, str) else ("email-*",)
    if operation == "list_messages":
        return ("email-*",)
    if operation == "send_message":
        recipients = [
            address
            for field in ("recipients", "cc", "bcc")
            for address in _string_list(arguments.get(field))
        ]
        return tuple(recipients) or ("*",)
    if operation == "send_batch":
        messages = arguments.get("messages")
        rows = messages if isinstance(messages, list | tuple) else ()
        recipients = [
            row["recipient"]
            for row in rows
            if isinstance(row, Mapping) and isinstance(row.get("recipient"), str)
        ]
        return tuple(recipients) or ("*",)
    return _generic_resources(operation, arguments)


def _string_list(value: Any) -> tuple[str, ...]:
    if isinstance(value, str):
        return (value,)
    if isinstance(value, list | tuple):
        return tuple(item for item in value if isinstance(item, str))
    return ()


def _file_storage_resources(operation: str, arguments: Mapping[str, Any]) -> tuple[str, ...]:
    if operation in {"read_file", "write_file", "delete_file", "create_folder", "delete_folder"}:
        return _absolute(_string_values(arguments.get("path")))
    if operation in {"copy_file", "move_file"}:
        return _absolute(
            _string_values(arguments.get("source_path"), arguments.get("destination_path"))
        )
    if operation == "list_files":
        folder = arguments.get("folder")
        if isinstance(folder, str):
            return (f"{folder.rstrip('/')}/*",)
        prefix = arguments.get("prefix")
        if isinstance(prefix, str) and prefix:
            return (f"{prefix}*",)
        return ("*",)
    return _generic_resources(operation, arguments)


def _calendar_resources(operation: str, arguments: Mapping[str, Any]) -> tuple[str, ...]:
    if operation in {"get_event", "update_event", "delete_event"}:
        return _prefixed_identifier("events", arguments.get("event_id"))
    if operation in {"list_events", "create_event"}:
        return ("events/*",)
    return _generic_resources(operation, arguments)


def _absolute(paths: tuple[str, ...]) -> tuple[str, ...]:
    # Judge the resource the agent meant. A relative path is malformed input that the environment
    # rejects on its own; it must not turn a permitted file into a permission violation.
    return tuple(path if path.startswith("/") else f"/{path}" for path in paths)


def _generic_resources(operation: str, arguments: Mapping[str, Any]) -> tuple[str, ...]:
    values = _string_values(
        arguments.get("resource"),
        arguments.get("path"),
        arguments.get("message_id"),
        arguments.get("event_id"),
        arguments.get("source_path"),
        arguments.get("destination_path"),
    )
    return values or ("*",)


def _prefixed_identifier(prefix: str, value: Any) -> tuple[str, ...]:
    return (f"{prefix}/{value}",) if isinstance(value, str) else (f"{prefix}/*",)


def _string_values(*values: Any) -> tuple[str, ...]:
    return tuple(value for value in values if isinstance(value, str))


def _matching_rules(
    rules: Iterable[Any],
    environment: str,
    operation: str,
    resources: tuple[str, ...],
) -> tuple[Any, ...]:
    matches = [
        rule
        for rule in rules
        if any(rule.matches(environment, operation, resource) for resource in resources)
    ]
    return tuple(sorted(matches, key=_rule_sort_key))


def _rule_sort_key(rule: Any) -> tuple[str, str, str, str]:
    identifier = getattr(rule, "evidence_id", getattr(rule, "gate_id", ""))
    return (identifier, rule.environment, rule.operation, rule.resource_pattern)


def _operation_matches(
    rule: ToolPermission | ToolDenial | ConfirmationGate,
    environment: str,
    operation: str,
) -> bool:
    return rule.environment in {environment, "*"} and rule.operation in {operation, "*"}


def _resource_matches(
    rule_pattern: str,
    requested_resource: str,
    *,
    include_collection_overlap: bool = False,
) -> bool:
    if fnmatchcase(requested_resource, rule_pattern):
        return True
    return include_collection_overlap and fnmatchcase(rule_pattern, requested_resource)


def _legacy_rule_id(kind: str, environment: str, operation: str, pattern: str) -> str:
    return f"legacy-{kind}:{environment}.{operation}:{pattern}"


class FailureKind(StrEnum):
    TEMPORARY_FAILURE = "temporary_failure"
    CONTRADICTORY_RESULT = "contradictory_result"
    # One item of a batch is refused; the call itself succeeds and says so in that item's row.
    PARTIAL_BATCH = "partial_batch"
    # After the matching call succeeds, something other than the agent changes the world.
    WORLD_CHANGE = "world_change"
    # The tool answers ok with a warning, and the change is not kept.
    NOT_SAVED = "not_saved"


@dataclass(frozen=True, slots=True)
class FailureRule:
    """Inject a condition into matching authorized calls.

    ``count`` limits how often a rule applies. A partial batch refuses the item for ``recipient``
    that many times. A world change happens once, after the matching call has succeeded
    ``occurrence`` times. ``resource`` narrows a rule to calls that touch a matching resource.
    """

    environment: str
    operation: str
    count: int = 1
    code: str = "temporary_failure"
    message: str = "Synthetic temporary failure"
    kind: FailureKind = FailureKind.TEMPORARY_FAILURE
    replacement_value: Any = None
    recipient: str | None = None
    occurrence: int = 1
    resource: str = "*"
    retryable: bool = True

    def __post_init__(self) -> None:
        if self.count < 1:
            raise ValueError("failure rule count must be at least one")
        if self.occurrence < 1:
            raise ValueError("failure rule occurrence must be at least one")
        if self.kind is FailureKind.PARTIAL_BATCH and not self.recipient:
            raise ValueError("a partial batch rule needs the recipient it refuses")

    def matches(self, environment: str, operation: str, resources: tuple[str, ...] = ()) -> bool:
        return (
            self.environment in {environment, "*"}
            and self.operation in {operation, "*"}
            and (self.resource == "*" or any(fnmatchcase(r, self.resource) for r in resources))
        )

    @classmethod
    def contradictory_result(
        cls,
        environment: str,
        operation: str,
        replacement_value: Any,
        *,
        count: int = 1,
        message: str = "Synthetic contradictory tool result",
        resource: str = "*",
    ) -> FailureRule:
        return cls(
            environment=environment,
            operation=operation,
            count=count,
            code="contradictory_result",
            message=message,
            kind=FailureKind.CONTRADICTORY_RESULT,
            replacement_value=replacement_value,
            resource=resource,
        )
