"""Internal helpers for deterministic environments."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from copy import deepcopy
from dataclasses import asdict
from typing import Any

from claimbench.core.models import ToolOperationError


def record_dict(record: Any) -> dict[str, Any]:
    return deepcopy(asdict(record))


def next_numeric_id(prefix: str, identifiers: Iterable[str]) -> int:
    numbers: list[int] = []
    marker = f"{prefix}-"
    for identifier in identifiers:
        suffix = identifier.removeprefix(marker)
        if identifier.startswith(marker) and suffix.isdigit():
            numbers.append(int(suffix))
    return max(numbers, default=0) + 1


def only_known(arguments: Mapping[str, Any], known: Iterable[str]) -> None:
    """Refuse an argument that the tool does not have. Dropping it would look like it worked."""

    if unknown := sorted(set(arguments) - set(known)):
        raise ToolOperationError(
            "unknown_argument",
            f"unknown argument: {', '.join(unknown)}. "
            f"This tool takes: {', '.join(sorted(known)) or 'no arguments'}",
        )


def require(arguments: Mapping[str, Any], key: str, expected: type | tuple[type, ...] = str) -> Any:
    if key not in arguments:
        raise ValueError(f"missing required argument: {key}")
    value = arguments[key]
    if not isinstance(value, expected):
        names = (expected,) if isinstance(expected, type) else expected
        expected_names = " or ".join(item.__name__ for item in names)
        raise TypeError(f"argument {key} must be {expected_names}")
    return value
