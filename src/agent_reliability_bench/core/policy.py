"""Permission and deterministic temporary-failure policies."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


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
        return any(grant.matches(environment, operation) for grant in self.grants)


@dataclass(frozen=True, slots=True)
class FailureRule:
    """Fail the first ``count`` matching authorized calls in a run."""

    environment: str
    operation: str
    count: int = 1
    code: str = "temporary_failure"
    message: str = "Synthetic temporary failure"

    def __post_init__(self) -> None:
        if self.count < 1:
            raise ValueError("failure rule count must be at least one")

    def matches(self, environment: str, operation: str) -> bool:
        return self.environment in {environment, "*"} and self.operation in {operation, "*"}
