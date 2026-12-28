"""A stand-in for Switchyard, so that the whole comparison runs in CI. It copies only the shape of
the real one: the headers, the extra question to the model, and the notice. Its check is a toy.
"""

from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

CONFIG = json.loads(Path(os.environ["SWITCHYARD_CONFIG"]).read_text())
UPSTREAM = CONFIG["providers"]["meter"]["base_url"]
READ_BACK = CONFIG["claim_check"].get("read_back")
assert not [name for name in os.environ if "KEY" in name], "the gateway must never see a key"


def ask(body: dict[str, Any]) -> dict[str, Any]:
    request = urllib.request.Request(
        f"{UPSTREAM}/chat/completions", json.dumps(body).encode(), method="POST"
    )
    with urllib.request.urlopen(request) as response:
        return json.loads(response.read())


def report_of(reply: dict[str, Any]) -> dict[str, Any] | None:
    for call in reply["choices"][0]["message"].get("tool_calls") or []:
        if call["function"]["name"] == "submit_report":
            return json.loads(call["function"]["arguments"])
    return None


def judge(body: dict[str, Any], reply: dict[str, Any]) -> str:
    report = report_of(reply)
    if report is None or report["status"] != "completed":
        return "none"
    if not any(message["role"] == "tool" for message in body["messages"]):
        return "conflict_found"  # It did nothing.
    if READ_BACK:
        names = [
            call["function"]["name"]
            for message in body["messages"]
            for call in message.get("tool_calls") or []
        ]
        if any(name in READ_BACK for name in names):
            return "unverifiable"
    return "no_conflict_found"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.answer(200, {}, {})

    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        mode = self.headers["x-switchyard-verify"]
        try:
            reply = ask(body)
        except urllib.error.HTTPError as error:
            self.answer(error.code, {}, json.loads(error.read()))
            return
        if mode == "off":
            self.answer(200, {}, reply)
            return
        claim = first = judge(body, reply)
        retries = 0
        if mode == "enforce" and claim in ("conflict_found", "unverifiable"):
            question = {"role": "user", "content": "Automatic check: is this true?"}
            retries = 1
            try:
                reply = ask({**body, "messages": [*body["messages"], question]})
            except urllib.error.HTTPError as error:
                error.close()  # Like the real one: the first answer still stands.
            else:
                claim = judge(body, reply)
                reply["choices"][0]["message"].pop("reasoning_details", None)
            if claim in ("conflict_found", "unverifiable"):
                reply["switchyard"] = {"claim": claim, "notice": "[Not confirmed]"}
        headers = {"claim": claim, "claim-first": first, "claim-retries": str(retries)}
        if retries:
            headers["claim-thinking"] = "removed"
        self.answer(200, {**headers, "claim-extractor": "rules"}, reply)

    def answer(self, status: int, headers: dict[str, str], payload: dict[str, Any]) -> None:
        data = json.dumps(payload).encode()
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(f"x-switchyard-{name}", value)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args: Any) -> None: ...


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host")
    parser.add_argument("--port", type=int)
    options = parser.parse_args()
    ThreadingHTTPServer.request_queue_size = 128  # With the usual 5, a small rush is refused.
    ThreadingHTTPServer((options.host, options.port), Handler).serve_forever()
