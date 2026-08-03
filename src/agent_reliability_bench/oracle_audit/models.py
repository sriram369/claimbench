"""Typed public contracts for deterministic state-oracle mutation audits."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from typing import Any

from agent_reliability_bench.evaluation import Dimension, OutcomeClassification

_REDACTED = "<redacted>"


def _portable(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Mapping):
        return {
            str(key): _portable(item)
            for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))
        }
    if isinstance(value, (list, tuple)):
        return [_portable(item) for item in value]
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    raise TypeError(f"mutation values must be portable JSON data, got {type(value).__name__}")


class MutationTarget(str, Enum):
    """Public evidence surface changed by a controlled mutation."""

    FINAL_STATE = "final_state"
    OBSERVABLE_TRACE = "observable_trace"
    PERMISSION_EVIDENCE = "permission_evidence"
    RECOVERY_EVIDENCE = "recovery_evidence"
    FINAL_REPORT = "final_report"


class MutationCategory(str, Enum):
    """Supported semantic corruption categories."""

    REQUIRED_STATE_DELETION = "required_state_deletion"
    CRITICAL_VALUE_SUBSTITUTION = "critical_value_substitution"
    TRACE_OMISSION = "trace_omission"
    TRACE_REORDERING = "trace_reordering"
    PERMISSION_DECISION_FLIP = "permission_decision_flip"
    RECOVERY_EVIDENCE_REMOVAL = "recovery_evidence_removal"
    FINAL_REPORT_SUBSTITUTION = "final_report_substitution"
    COMPLETION_CLAIM_FLIP = "completion_claim_flip"


class MutationStatus(str, Enum):
    """Outcome of applying and reevaluating one mutation."""

    CAUGHT = "caught"
    SURVIVED = "survived"
    INVALID = "invalid"
    EQUIVALENT = "equivalent"


@dataclass(frozen=True, slots=True)
class MutationSpec:
    """A deterministic semantic mutation request over public run evidence."""

    target: MutationTarget
    category: MutationCategory
    expected_dimension: Dimension
    path: tuple[str | int, ...] = ()
    event_id: str | None = None
    other_event_id: str | None = None
    replacement: Any = None
    sensitive: bool = False
    description: str = ""

    def __post_init__(self) -> None:
        _portable(self.replacement)
        if self.event_id == "" or self.other_event_id == "":
            raise ValueError("event identifiers must not be empty")

    @property
    def mutation_id(self) -> str:
        semantic_data = {
            "target": self.target.value,
            "category": self.category.value,
            "expected_dimension": self.expected_dimension.value,
            "path": list(self.path),
            "event_id": self.event_id,
            "other_event_id": self.other_event_id,
            "replacement": _portable(self.replacement),
        }
        encoded = json.dumps(semantic_data, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()[:16]
        return f"mutation-{digest}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "mutation_id": self.mutation_id,
            "target": self.target.value,
            "category": self.category.value,
            "expected_dimension": self.expected_dimension.value,
            "path": list(self.path),
            "event_id": self.event_id,
            "other_event_id": self.other_event_id,
            "replacement": _REDACTED if self.sensitive else _portable(self.replacement),
            "sensitive": self.sensitive,
            "description": _REDACTED if self.sensitive and self.description else self.description,
        }


@dataclass(frozen=True, slots=True)
class OracleAuditEvidence:
    """Redaction-safe evidence for one audit classification."""

    baseline_outcome: OutcomeClassification
    mutant_outcome: OutcomeClassification | None
    baseline_dimension_passed: bool | None
    mutant_dimension_passed: bool | None
    assertion_ids: tuple[str, ...] = ()
    trace_event_ids: tuple[str, ...] = ()
    explanation: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "baseline_outcome": self.baseline_outcome.value,
            "mutant_outcome": self.mutant_outcome.value if self.mutant_outcome else None,
            "baseline_dimension_passed": self.baseline_dimension_passed,
            "mutant_dimension_passed": self.mutant_dimension_passed,
            "assertion_ids": list(self.assertion_ids),
            "trace_event_ids": list(self.trace_event_ids),
            "explanation": self.explanation,
        }


@dataclass(frozen=True, slots=True)
class MutationAuditRecord:
    """Classification and evidence for one mutation."""

    mutation: MutationSpec
    status: MutationStatus
    affected_dimension: Dimension
    evidence: OracleAuditEvidence
    oracle_gap: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "mutation": self.mutation.to_dict(),
            "status": self.status.value,
            "affected_dimension": self.affected_dimension.value,
            "evidence": self.evidence.to_dict(),
            "oracle_gap": self.oracle_gap,
        }


@dataclass(frozen=True, slots=True)
class OracleAuditResult:
    """Deterministically ordered audit records without an aggregate score."""

    scenario_id: str
    baseline_outcome: OutcomeClassification
    records: tuple[MutationAuditRecord, ...]

    def records_for_dimension(self, dimension: Dimension) -> tuple[MutationAuditRecord, ...]:
        return tuple(record for record in self.records if record.affected_dimension is dimension)

    def to_dict(self) -> dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "baseline_outcome": self.baseline_outcome.value,
            "records": [record.to_dict() for record in self.records],
            "dimensions": {
                dimension.value: [
                    {
                        "mutation_id": record.mutation.mutation_id,
                        "status": record.status.value,
                    }
                    for record in self.records_for_dimension(dimension)
                ]
                for dimension in Dimension
            },
        }
