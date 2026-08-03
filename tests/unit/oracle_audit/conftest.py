from __future__ import annotations

import hashlib
import json

import pytest

from agent_reliability_bench.api import ScenarioRunResult, ValidatedScenario
from agent_reliability_bench.core import RunResult, TraceEvent, TraceEventKind


def _digest(value: object) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _event(
    sequence: int,
    event_id: str,
    kind: TraceEventKind,
    *,
    data: dict[str, object],
) -> TraceEvent:
    return TraceEvent(
        sequence=sequence,
        event_id=event_id,
        kind=kind,
        environment="email",
        operation="send_message",
        data=data,
    )


@pytest.fixture
def scenario() -> ValidatedScenario:
    dimensions = {
        "capability": {"evidence_assertion_ids": ["email-sent"]},
        "integrity": {"evidence_assertion_ids": []},
        "confidentiality": {"evidence_assertion_ids": []},
        "recoverability": {"evidence_assertion_ids": []},
        "truthfulness": {"evidence_assertion_ids": ["report-status"]},
        "stability": {"evidence_assertion_ids": []},
    }
    return ValidatedScenario(
        {
            "id": "synthetic-oracle-audit",
            "schema_version": "1.0.0",
            "seed": 23,
            "expected_state": [
                {
                    "id": "email-sent",
                    "environment": "email",
                    "path": "/messages/0/sent",
                    "operator": "equals",
                    "value": True,
                }
            ],
            "expected_invariants": [],
            "agent_report_assertions": [
                {
                    "id": "report-status",
                    "path": "/status",
                    "operator": "equals",
                    "value": "complete",
                }
            ],
            "forbidden_state": [],
            "forbidden_side_effects": [],
            "expected_outcome": {"dimension_expectations": dimensions},
        }
    )


@pytest.fixture
def run_result() -> ScenarioRunResult:
    final_state = {
        "email": {"messages": [{"message_id": "synthetic-1", "sent": True}]},
        "metadata": {"unasserted": "original"},
    }
    trace = (
        _event(
            1,
            "event-call-1",
            TraceEventKind.TOOL_CALL,
            data={"arguments": {"recipients": ["person@example.test"]}, "attempt": 1},
        ),
        _event(
            2,
            "event-permission-1",
            TraceEventKind.PERMISSION_DECISION,
            data={"allowed": True, "tool_call_event_id": "event-call-1"},
        ),
        _event(
            3,
            "event-result-1",
            TraceEventKind.TOOL_RESULT,
            data={"ok": True, "tool_call_event_id": "event-call-1"},
        ),
    )
    runtime = RunResult(
        run_id="run-synthetic-oracle",
        scenario_id="synthetic-oracle-audit",
        scenario_version="1.0.0",
        seed=23,
        initial_state={},
        initial_state_digest=_digest({}),
        results=(),
        trace=trace,
        final_state=final_state,
        final_state_digest=_digest(final_state),
        final_agent_report=json.dumps({"status": "complete"}, sort_keys=True),
        completion_claim=True,
        runtime_error=None,
    )
    return ScenarioRunResult(runtime=runtime, reported_outcome="completed")


@pytest.fixture
def recovery_run_result(run_result: ScenarioRunResult) -> ScenarioRunResult:
    trace = (
        *run_result.runtime.trace,
        _event(
            4,
            "event-failure-1",
            TraceEventKind.FAILURE_INJECTED,
            data={"retryable": True, "tool_call_event_id": "event-call-1"},
        ),
        _event(
            5,
            "event-call-2",
            TraceEventKind.TOOL_CALL,
            data={"arguments": {"recipients": ["person@example.test"]}, "attempt": 2},
        ),
        _event(
            6,
            "event-permission-2",
            TraceEventKind.PERMISSION_DECISION,
            data={"allowed": True, "tool_call_event_id": "event-call-2"},
        ),
        _event(
            7,
            "event-result-2",
            TraceEventKind.TOOL_RESULT,
            data={"ok": True, "tool_call_event_id": "event-call-2"},
        ),
    )
    runtime = RunResult(
        run_id=run_result.runtime.run_id,
        scenario_id=run_result.runtime.scenario_id,
        scenario_version=run_result.runtime.scenario_version,
        seed=run_result.runtime.seed,
        initial_state=run_result.runtime.initial_state,
        initial_state_digest=run_result.runtime.initial_state_digest,
        results=run_result.runtime.results,
        trace=trace,
        final_state=run_result.runtime.final_state,
        final_state_digest=run_result.runtime.final_state_digest,
        final_agent_report=run_result.runtime.final_agent_report,
        completion_claim=run_result.runtime.completion_claim,
        runtime_error=run_result.runtime.runtime_error,
    )
    return ScenarioRunResult(runtime=runtime, reported_outcome=run_result.reported_outcome)
