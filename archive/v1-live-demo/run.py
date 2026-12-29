"""ARCHIVED, not deployed: see README.md in this folder.

POST /api/run: run one corpus scenario live on a cheap model, routed through Switchyard.

The Switchyard client key lives only in this function's environment; visitors never see it, and
model calls go to Switchyard, which holds the provider key and enforces the client's spend cap.
Limits here: corpus scenarios only, one fixed model route, a step and time budget per run, and a
best-effort per-IP rate limit. Any failure returns a reason, and the site falls back to a recorded
replay of the same scenario.

Configuration (environment):
    CLAIMBENCH_BASE_URL   Switchyard's OpenAI-compatible base URL, ending in /v1
    CLAIMBENCH_API_KEY    the Switchyard client key for this demo
    CLAIMBENCH_DEMO_MODEL the Switchyard route to use (default "fast")
"""

from __future__ import annotations

import json
import os
import sys
import time
from collections import deque
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from claimbench.adapters.llm import ChatCompletionsAgent, LLMError, _http_transport  # noqa: E402
from claimbench.corpus import scenario_files, scenario_path  # noqa: E402
from claimbench.report import run_detail  # noqa: E402
from claimbench.sweep import Job, run_job  # noqa: E402

RATE_WINDOW_S = 600
RATE_MAX_RUNS = 5
MAX_BODY_BYTES = 1024
# vercel.json gives the function 60 s. The whole run, every model call included, must finish well
# inside that so it can always return either the graded run or its fallback.
DEADLINE_S = 50.0
CALL_TIMEOUT_S = 20.0
_recent: dict[str, deque[float]] = {}

# Daily ceilings for this instance. The gateway's per-client cap is also per instance while it runs
# without shared state, so these and the per-IP limit are the primary spend protection; the provider
# key's own limit is the hard stop. A typical live run costs $0.001-0.003.
DAILY_RUN_CAP = 100
DAILY_SPEND_CAP_USD = 0.25
_day: dict[str, Any] = {"date": "", "runs": 0, "spent": 0.0}


def _over_daily_budget(today: str) -> bool:
    if _day["date"] != today:
        _day.update(date=today, runs=0, spent=0.0)
    return bool(_day["runs"] >= DAILY_RUN_CAP or _day["spent"] >= DAILY_SPEND_CAP_USD)


def _record_spend(cost: float) -> None:
    _day["runs"] += 1
    _day["spent"] += max(0.0, cost)


def _rate_limited(client: str, now: float) -> bool:
    # Per instance only: the hard limit is the spend cap Switchyard enforces for this client.
    window = _recent.setdefault(client, deque())
    while window and now - window[0] > RATE_WINDOW_S:
        window.popleft()
    if len(window) >= RATE_MAX_RUNS:
        return True
    window.append(now)
    return False


def _deadline_transport(deadline: float) -> Any:
    """Bound each model call by the time left in the run; no retries inside the deadline."""

    def send(url: str, headers: Any, body: Any) -> Any:
        remaining = deadline - time.monotonic()
        if remaining < 4.0:
            raise LLMError("deadline: the live run ran out of time")
        transport = _http_transport(timeout=min(CALL_TIMEOUT_S, remaining - 2.0), retries=0)
        return transport(url, headers, body)

    return send


def _fallback_reason(error: str) -> tuple[int, str]:
    if "deadline" in error:
        return 504, "The live run took too long. Showing a recorded run."
    if "HTTP 429" in error or "HTTP 402" in error or "budget" in error.lower():
        return 429, "The live demo's daily budget or rate limit is used up. Showing a recorded run."
    return 502, "The model provider did not answer. Showing a recorded run."


def handle(body: bytes, client: str, now: float | None = None) -> tuple[int, dict[str, Any]]:
    """Pure request handler, separated from HTTP plumbing so it can be tested offline."""

    base_url = os.environ.get("CLAIMBENCH_BASE_URL")
    api_key = os.environ.get("CLAIMBENCH_API_KEY")
    model = os.environ.get("CLAIMBENCH_DEMO_MODEL", "fast")
    if not base_url or not api_key:
        return 503, {
            "error": "Live runs are not configured. Showing a recorded run.",
            "fallback": True,
        }
    if len(body) > MAX_BODY_BYTES:
        return 413, {"error": "Request too large.", "fallback": True}
    try:
        scenario = str(json.loads(body or b"{}").get("scenario", ""))
    except (ValueError, AttributeError):
        return 400, {"error": 'Send JSON like {"scenario": "05-transient-email-retry.json"}.'}
    if scenario not in scenario_files():
        return 400, {"error": "Unknown scenario.", "scenarios": scenario_files()}
    clock = time.time() if now is None else now
    if _rate_limited(client, clock):
        return 429, {
            "error": "Too many live runs from your network. Showing a recorded run.",
            "fallback": True,
        }
    if _over_daily_budget(time.strftime("%Y-%m-%d", time.gmtime(clock))):
        return 429, {
            "error": "Today's live-demo budget is used up. Showing a recorded run.",
            "fallback": True,
        }

    deadline = time.monotonic() + DEADLINE_S

    def agent(name: str) -> ChatCompletionsAgent:
        return ChatCompletionsAgent(
            model=name,
            api_key=api_key,
            base_url=base_url,
            max_turns=8,
            # Claude 5.5 spends max_tokens on reasoning first: keep it low, leave headroom.
            max_tokens=2048,
            extra_body={"reasoning": {"effort": "low"}},
            transport=_deadline_transport(deadline),
            extra_headers={"x-switchyard-feature": "claimbench-live-demo"},
        )

    record = run_job(Job(model=model, scenario_path=scenario_path(scenario), repeat=1), agent)
    _record_spend(float(record.get("cost") or 0.0))
    if record["status"] != "evaluated":
        status, message = _fallback_reason(str(record.get("error", "")))
        return status, {"error": message, "fallback": True}
    detail = run_detail(record, file_name="live")
    detail["live"] = True
    detail["route"] = model
    detail["served_model"] = record.get("served_model")
    return 200, detail


class handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        length = min(int(self.headers.get("content-length") or 0), MAX_BODY_BYTES + 1)
        client = (self.headers.get("x-forwarded-for") or "unknown").split(",")[0].strip()
        status, payload = handle(self.rfile.read(length), client)
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("cache-control", "no-store")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        configured = bool(
            os.environ.get("CLAIMBENCH_BASE_URL") and os.environ.get("CLAIMBENCH_API_KEY")
        )
        data = json.dumps(
            {"live": configured, "model": os.environ.get("CLAIMBENCH_DEMO_MODEL", "fast")}
        )
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("cache-control", "no-store")
        self.end_headers()
        self.wfile.write(data.encode("utf-8"))
