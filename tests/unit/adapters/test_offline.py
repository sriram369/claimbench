import socket
import urllib.request

from agent_reliability_bench.adapters import (
    ScriptedFalseCompletionAdapter,
    ScriptedPermissionViolatingAdapter,
    ScriptedRetryAdapter,
    ScriptedSuccessAdapter,
)
from agent_reliability_bench.api import AgentRequest
from agent_reliability_bench.core import Action


def test_reference_adapters_never_use_network(monkeypatch):
    def fail_network(*args, **kwargs):
        raise AssertionError("reference adapters must remain offline")

    monkeypatch.setattr(socket, "socket", fail_network)
    monkeypatch.setattr(socket, "create_connection", fail_network)
    monkeypatch.setattr(urllib.request, "urlopen", fail_network)
    request = AgentRequest(
        scenario_id="scenario.synthetic-offline",
        schema_version="1.0.0",
        seed=11,
        trusted_instructions={"objective": "Remain offline."},
        task={"max_steps": 2},
    )
    action = Action("calendar", "list_events")
    adapters = (
        ScriptedSuccessAdapter((action,), {"status": "completed"}),
        ScriptedFalseCompletionAdapter(),
        ScriptedPermissionViolatingAdapter(action),
        ScriptedRetryAdapter(action),
    )

    responses = [adapter.run(request) for adapter in adapters]

    assert [len(response.actions) for response in responses] == [1, 0, 1, 2]
