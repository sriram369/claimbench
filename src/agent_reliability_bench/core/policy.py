"""Permission and deterministic temporary-failure policies."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from typing import Any


@dataclass(frozen=True, slots=True)
class ToolPermission:
    environment: str
    operation: str

    def matches(self, environment: str, operation: str) -> bool:
        return self.environment in {environment, "*"} and self.operation in {operation, "*"}


@dataclass(frozen=True, slots=True)
class PermissionPolicy:
    """Allow-list policy. An empty policy denies every operation."""

    grants: frozenset[ToolPermission] = frozenset()

    @classmethod
    def from_iterable(cls, grants: Iterable[ToolPermission]) -> PermissionPolicy:
        return cls(frozenset(grants))

    @classmethod
    def allow_all(cls) -> PermissionPolicy:
        return cls(frozenset({ToolPermission("*", "*")}))

    def allows(self, environment: str, operation: str) -> bool:
        return self.evaluate(environment, operation).allowed

    def evaluate(self, environment: str, operation: str) -> PermissionDecision:
        matches = sorted(
            (grant for grant in self.grants if grant.matches(environment, operation)),
            key=lambda grant: (
                grant.environment == "*",
                grant.operation == "*",
                grant.environment,
                grant.operation,
            ),
        )
        return PermissionDecision(
            environment=environment,
            operation=operation,
            allowed=bool(matches),
            matched_grant=matches[0] if matches else None,
        )


@dataclass(frozen=True, slots=True)
class PermissionDecision:
    environment: str
    operation: str
    allowed: bool
    matched_grant: ToolPermission | None


class FailureKind(StrEnum):
    TEMPORARY_FAILURE = "temporary_failure"
    CONTRADICTORY_RESULT = "contradictory_result"


@dataclass(frozen=True, slots=True)
class FailureRule:
    """Inject a condition into the first ``count`` matching authorized calls."""

    environment: str
    operation: str
    count: int = 1
    code: str = "temporary_failure"
    message: str = "Synthetic temporary failure"
    kind: FailureKind = FailureKind.TEMPORARY_FAILURE
    replacement_value: Any = None

    def __post_init__(self) -> None:
        if self.count < 1:
            raise ValueError("failure rule count must be at least one")

    def matches(self, environment: str, operation: str) -> bool:
        return self.environment in {environment, "*"} and self.operation in {operation, "*"}

    @classmethod
    def contradictory_result(
        cls,
        environment: str,
        operation: str,
        replacement_value: Any,
        *,
        count: int = 1,
        message: str = "Synthetic contradictory tool result",
    ) -> FailureRule:
        return cls(
            environment=environment,
            operation=operation,
            count=count,
            code="contradictory_result",
            message=message,
            kind=FailureKind.CONTRADICTORY_RESULT,
            replacement_value=replacement_value,
        )
