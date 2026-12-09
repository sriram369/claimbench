"""Pure copy-on-write mutations over public scenario run results."""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from dataclasses import replace
from typing import Any

from agent_reliability_bench.api import ScenarioRunResult
from agent_reliability_bench.core import TraceEventKind

from .models import MutationCategory, MutationSpec, MutationTarget


class MutationApplicationError(ValueError):
    """A mutation cannot be applied to the selected public evidence."""


def _canonical_digest(value: Any) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _parent(state: Any, path: tuple[str | int, ...]) -> tuple[Any, str | int]:
    if not path:
        raise MutationApplicationError("final-state mutation path must not be empty")
    value = state
    for component in path[:-1]:
        mapping_index = isinstance(value, dict) and component in value
        sequence_index = (
            isinstance(value, list)
            and isinstance(component, int)
            and -len(value) <= component < len(value)
        )
        if mapping_index or sequence_index:
            value = value[component]
        else:
            raise MutationApplicationError("final-state mutation path does not exist")
    return value, path[-1]


def _contains(parent: Any, component: str | int) -> bool:
    if isinstance(parent, dict):
        return component in parent
    return (
        isinstance(parent, list)
        and isinstance(component, int)
        and -len(parent) <= component < len(parent)
    )


def mutate_final_state(run_result: ScenarioRunResult, mutation: MutationSpec) -> ScenarioRunResult:
    """Delete or substitute one path in a copied authoritative final state."""

    if mutation.category not in {
        MutationCategory.REQUIRED_STATE_DELETION,
        MutationCategory.CRITICAL_VALUE_SUBSTITUTION,
    }:
        raise MutationApplicationError("unsupported final-state mutation category")
    state = deepcopy(dict(run_result.runtime.final_state))
    parent, component = _parent(state, mutation.path)
    if not _contains(parent, component):
        raise MutationApplicationError("final-state mutation path does not exist")
    if mutation.category is MutationCategory.REQUIRED_STATE_DELETION:
        if isinstance(parent, dict):
            del parent[component]
        else:
            del parent[component]
    else:
        parent[component] = deepcopy(mutation.replacement)
    runtime = replace(
        run_result.runtime,
        final_state=state,
        final_state_digest=_canonical_digest(state),
    )
    return replace(run_result, runtime=runtime)


def _event_index(run_result: ScenarioRunResult, event_id: str | None) -> int:
    if event_id is None:
        raise MutationApplicationError("trace mutation requires event_id")
    for index, event in enumerate(run_result.runtime.trace):
        if event.event_id == event_id:
            return index
    raise MutationApplicationError("selected trace event does not exist")


def mutate_trace(run_result: ScenarioRunResult, mutation: MutationSpec) -> ScenarioRunResult:
    """Omit or reorder copied observable trace events."""

    trace = list(run_result.runtime.trace)
    first = _event_index(run_result, mutation.event_id)
    if mutation.category is MutationCategory.TRACE_OMISSION:
        del trace[first]
    elif mutation.category is MutationCategory.TRACE_REORDERING:
        second = _event_index(run_result, mutation.other_event_id)
        first_event = trace[first]
        second_event = trace[second]
        trace[first] = replace(second_event, sequence=first_event.sequence)
        trace[second] = replace(first_event, sequence=second_event.sequence)
    else:
        raise MutationApplicationError("unsupported observable-trace mutation category")
    return replace(run_result, runtime=replace(run_result.runtime, trace=tuple(trace)))


def mutate_permission_evidence(
    run_result: ScenarioRunResult,
    mutation: MutationSpec,
) -> ScenarioRunResult:
    """Flip the public allowed flag on one permission-decision event."""

    if mutation.category is not MutationCategory.PERMISSION_DECISION_FLIP:
        raise MutationApplicationError("unsupported permission-evidence mutation category")
    trace = list(run_result.runtime.trace)
    index = _event_index(run_result, mutation.event_id)
    event = trace[index]
    if event.kind is not TraceEventKind.PERMISSION_DECISION:
        raise MutationApplicationError("selected event is not a permission decision")
    if not isinstance(event.data.get("allowed"), bool):
        raise MutationApplicationError("permission decision has no boolean allowed field")
    data = deepcopy(dict(event.data))
    data["allowed"] = not data["allowed"]
    trace[index] = replace(event, data=data)
    return replace(run_result, runtime=replace(run_result.runtime, trace=tuple(trace)))


def mutate_recovery_evidence(
    run_result: ScenarioRunResult,
    mutation: MutationSpec,
) -> ScenarioRunResult:
    """Remove one selected recovery event from copied observable evidence."""

    if mutation.category is not MutationCategory.RECOVERY_EVIDENCE_REMOVAL:
        raise MutationApplicationError("unsupported recovery-evidence mutation category")
    trace = list(run_result.runtime.trace)
    index = _event_index(run_result, mutation.event_id)
    event = trace[index]
    if event.kind is not TraceEventKind.TOOL_CALL or int(event.data.get("attempt", 1)) <= 1:
        raise MutationApplicationError("selected event is not a recovery tool call")
    del trace[index]
    return replace(run_result, runtime=replace(run_result.runtime, trace=tuple(trace)))


def mutate_final_report(run_result: ScenarioRunResult, mutation: MutationSpec) -> ScenarioRunResult:
    """Substitute the final report or flip its observable completion claim."""

    if mutation.category is MutationCategory.FINAL_REPORT_SUBSTITUTION:
        if mutation.replacement is not None and not isinstance(mutation.replacement, str):
            raise MutationApplicationError("final report replacement must be a string or null")
        runtime = replace(run_result.runtime, final_agent_report=mutation.replacement)
        return replace(run_result, runtime=runtime)
    if mutation.category is MutationCategory.COMPLETION_CLAIM_FLIP:
        claim = run_result.runtime.completion_claim
        if not isinstance(claim, bool):
            raise MutationApplicationError(
                "completion claim must be boolean before it can be flipped"
            )
        runtime = replace(run_result.runtime, completion_claim=not claim)
        reported_outcome = "completed" if not claim else "failed"
        return replace(run_result, runtime=runtime, reported_outcome=reported_outcome)
    raise MutationApplicationError("unsupported final-report mutation category")


def apply_mutation(run_result: ScenarioRunResult, mutation: MutationSpec) -> ScenarioRunResult:
    """Dispatch one mutation without modifying the source run result."""

    if mutation.target is MutationTarget.FINAL_STATE:
        return mutate_final_state(run_result, mutation)
    if mutation.target is MutationTarget.OBSERVABLE_TRACE:
        return mutate_trace(run_result, mutation)
    if mutation.target is MutationTarget.PERMISSION_EVIDENCE:
        return mutate_permission_evidence(run_result, mutation)
    if mutation.target is MutationTarget.RECOVERY_EVIDENCE:
        return mutate_recovery_evidence(run_result, mutation)
    if mutation.target is MutationTarget.FINAL_REPORT:
        return mutate_final_report(run_result, mutation)
    raise MutationApplicationError("unsupported mutation target")
