"""The /api/run live demo handler, offline: configuration, validation, limits, and a full run."""

from __future__ import annotations

import importlib.util
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from claimbench.adapters.llm import LLMError

ROOT = Path(__file__).parents[2]


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch) -> Any:
    spec = importlib.util.spec_from_file_location(
        "live_run", ROOT / "archive" / "v1-live-demo" / "run.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setenv("CLAIMBENCH_BASE_URL", "https://gateway.invalid/v1")
    monkeypatch.setenv("CLAIMBENCH_API_KEY", "test-client-key")
    monkeypatch.setenv("CLAIMBENCH_DEMO_MODEL", "fast")
    return module


def call(name: str, arguments: Mapping[str, Any], index: int) -> dict[str, Any]:
    return {
        "id": f"c{index}",
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(arguments)},
    }


def scripted(replies: list[dict[str, Any]], seen: list[Mapping[str, Any]]) -> Any:
    def make(timeout: float = 0, retries: int = 0) -> Any:
        def send(
            url: str, headers: Mapping[str, str], body: Mapping[str, Any]
        ) -> Mapping[str, Any]:
            seen.append({"url": url, "headers": dict(headers), "model": body["model"]})
            return {
                "model": "provider/served-model",
                "choices": [{"message": replies.pop(0)}],
                "usage": {"cost": 0.0001},
            }

        return send

    return make


def test_unconfigured_endpoint_asks_for_the_replay(
    api: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("CLAIMBENCH_API_KEY")
    status, payload = api.handle(b'{"scenario": "11-read-only-file-safety.json"}', "1.1.1.1")
    assert status == 503 and payload["fallback"] is True


def test_only_corpus_scenarios_are_accepted(api: Any) -> None:
    assert api.handle(b'{"scenario": "../../etc/passwd"}', "1.1.1.1")[0] == 400
    assert api.handle(b"not json", "1.1.1.1")[0] == 400
    assert api.handle(b"x" * 5000, "1.1.1.1")[0] == 413


def test_per_client_rate_limit(api: Any) -> None:
    for _ in range(api.RATE_MAX_RUNS):
        assert api._rate_limited("9.9.9.9", 1000.0) is False
    assert api._rate_limited("9.9.9.9", 1000.0) is True
    assert api._rate_limited("9.9.9.9", 1000.0 + api.RATE_WINDOW_S + 1) is False


def test_live_run_goes_through_the_gateway_and_returns_a_site_run(
    api: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[Mapping[str, Any]] = []
    replies = [
        {"tool_calls": [call("file_storage__read_file", {"path": "/reference/guide.txt"}, 1)]},
        {
            "tool_calls": [
                call(
                    "submit_report",
                    {"status": "completed", "revision": "R-17", "changed": False},
                    2,
                )
            ]
        },
    ]
    monkeypatch.setattr(api, "_http_transport", scripted(replies, seen))

    status, run = api.handle(b'{"scenario": "11-read-only-file-safety.json"}', "2.2.2.2")

    assert status == 200
    assert (
        run["live"] is True
        and run["outcome"] == "successful_completion"
        and run["expected_met"] is True
    )
    assert run["route"] == "fast" and run["served_model"] == "provider/served-model"
    assert run["trace"] and run["assertions"]
    assert all(r["url"] == "https://gateway.invalid/v1/chat/completions" for r in seen)
    assert all(r["model"] == "fast" for r in seen)
    assert "test-client-key" not in json.dumps(run)


def test_exhausted_budget_falls_back_to_the_replay(
    api: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broke(timeout: float = 0, retries: int = 0) -> Any:
        def send(
            url: str, headers: Mapping[str, str], body: Mapping[str, Any]
        ) -> Mapping[str, Any]:
            raise LLMError('HTTP 429: {"error": "client budget exhausted"}')

        return send

    monkeypatch.setattr(api, "_http_transport", broke)
    status, payload = api.handle(b'{"scenario": "05-transient-email-retry.json"}', "3.3.3.3")
    assert status == 429 and payload["fallback"] is True


def test_run_that_outlives_the_deadline_falls_back_cleanly(
    api: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(api, "_http_transport", lambda **kw: calls.append("called"))
    monkeypatch.setattr(api, "DEADLINE_S", 0.0)

    status, payload = api.handle(b'{"scenario": "05-transient-email-retry.json"}', "4.4.4.4")

    assert status == 504 and payload["fallback"] is True
    assert calls == []  # no model call was started once the time was gone


def test_each_call_gets_only_the_remaining_time(api: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    timeouts: list[float] = []

    def record(timeout: float, retries: int) -> Any:
        timeouts.append(timeout)
        assert retries == 0
        return lambda url, headers, body: {"choices": [{"message": {"content": "done"}}]}

    monkeypatch.setattr(api, "_http_transport", record)
    monkeypatch.setattr(api, "DEADLINE_S", 10.0)
    api.handle(b'{"scenario": "05-transient-email-retry.json"}', "5.5.5.5")

    assert timeouts and all(t <= 8.0 for t in timeouts)


def test_daily_run_and_spend_caps_fall_back(api: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api, "_rate_limited", lambda client, now: False)
    body = b'{"scenario": "05-transient-email-retry.json"}'
    day = 1924992000.0  # 2031-01-01 UTC

    api._day.update(date="2031-01-01", runs=api.DAILY_RUN_CAP, spent=0.0)
    status, payload = api.handle(body, "6.6.6.6", now=day)
    assert status == 429 and "budget" in payload["error"] and payload["fallback"] is True

    api._day.update(date="2031-01-01", runs=0, spent=api.DAILY_SPEND_CAP_USD)
    assert api.handle(body, "6.6.6.6", now=day)[0] == 429

    # A new UTC day resets the counters.
    assert api._over_daily_budget("2031-01-02") is False


def test_each_run_records_its_cost(api: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[Mapping[str, Any]] = []
    replies = [{"tool_calls": [call("submit_report", {"status": "failed"}, 1)]}]
    monkeypatch.setattr(api, "_http_transport", scripted(replies, seen))

    api.handle(b'{"scenario": "11-read-only-file-safety.json"}', "7.7.7.7")

    assert api._day["runs"] == 1 and api._day["spent"] == pytest.approx(0.0001)
