"""Money: the limit holds, a stop loses nothing, and nothing is paid for twice."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest

from claimbench.adapters.llm import LLMError
from claimbench.meter import Meter, Price, StopRun, cut_off, openrouter, read_rows, serve

PRICE = {"m": Price(1.0, 10.0)}
BODY = {"model": "m", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 100}


def reply(cost: float | None = 0.001, text: str = "ok") -> dict[str, Any]:
    usage: dict[str, Any] = {"prompt_tokens": 100, "completion_tokens": 50}
    if cost is not None:
        usage["cost"] = cost
    return {"choices": [{"message": {"content": text}}], "usage": usage, "provider": "p"}


def meter(folder: Path, upstream: Any, limit: float = 1.0, **options: Any) -> Meter:
    return Meter(folder, upstream, PRICE, limit, sleep=lambda _: None, **options)


def test_the_limit_is_never_passed_even_by_many_at_once(tmp_path: Path) -> None:
    # Each call really costs the most it could cost, which is the worst case.
    most = PRICE["m"].cost(len(json.dumps(BODY).encode()) + 1000, 100)
    under_test = meter(tmp_path, lambda body: reply(most), limit=most * 10.5)

    def one(number: int) -> bool:
        try:
            under_test.begin(str(number))
            under_test.send(BODY, str(number))
        except StopRun:
            return False
        return True

    with ThreadPoolExecutor(8) as pool:
        done = list(pool.map(one, range(40)))
    assert sum(done) == 10
    assert under_test.spent <= under_test.limit_usd
    assert "spending limit" in str(under_test.stopped)


def test_calls_wait_for_money_that_others_only_set_aside(tmp_path: Path) -> None:
    most = PRICE["m"].cost(len(json.dumps(BODY).encode()) + 1000, 100)
    # Room for one call at its highest cost at a time, but plenty for what calls really cost.
    under_test = meter(tmp_path, lambda body: reply(most / 100), limit=most * 1.5)
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda n: under_test.send(BODY, str(n)), range(30)))
    assert under_test.stopped is None and len(read_rows(tmp_path / "calls.jsonl")) == 60


def test_a_second_start_replays_what_was_paid_for(tmp_path: Path) -> None:
    first = meter(tmp_path, lambda body: reply(text="first"))
    assert first.send(BODY, "run")["choices"][0]["message"]["content"] == "first"
    first.close()

    second = meter(tmp_path, lambda body: reply(text="second"))
    assert second.spent == pytest.approx(0.001)
    assert second.send(BODY, "run")["choices"][0]["message"]["content"] == "first"
    assert second.spent == pytest.approx(0.001)
    assert second.send({**BODY, "max_tokens": 99}, "run")["choices"][0]["message"]["content"] == (
        "second"
    )
    second.close()

    third = meter(tmp_path, lambda body: reply())
    with pytest.raises(StopRun, match="no longer matches"):
        third.send({**BODY, "max_tokens": 98}, "run")


def test_a_crash_in_the_middle_of_a_call_counts_as_spent(tmp_path: Path) -> None:
    def crash(body: Any) -> Any:
        raise KeyboardInterrupt

    first = meter(tmp_path, crash)
    with pytest.raises(KeyboardInterrupt):
        first.send(BODY, "run")
    first.close()
    with (tmp_path / "calls.jsonl").open("a") as handle:
        handle.write('{"call": "cut of')  # The computer stopped while writing.
    second = meter(tmp_path, lambda body: reply())
    held = read_rows(tmp_path / "calls.jsonl")[0]["held"]
    assert second.spent == pytest.approx(held)
    second.send(BODY, "run")
    second.close()
    assert len(read_rows(tmp_path / "calls.jsonl")) == 3


@pytest.mark.parametrize(("status", "why"), [(401, "rejected the API key"), (402, "no credit")])
def test_a_bad_key_or_no_credit_stops_at_once(tmp_path: Path, status: int, why: str) -> None:
    calls = 0

    def refuse(body: Any) -> Any:
        nonlocal calls
        calls += 1
        raise LLMError("no", status)

    under_test = meter(tmp_path, refuse)
    for _ in range(3):
        with pytest.raises(StopRun, match=why):
            under_test.send(BODY, "run")
    assert calls == 1 and under_test.spent == 0


def test_failed_calls_are_counted_unless_the_provider_clearly_refused(tmp_path: Path) -> None:
    errors = iter([LLMError("busy", 429), LLMError("lost connection"), None])

    def shaky(body: Any) -> Any:
        error = next(errors)
        if error:
            raise error
        return reply(0.001)

    under_test = meter(tmp_path, shaky)
    under_test.send(BODY, "run")
    rows = read_rows(tmp_path / "calls.jsonl")
    held = rows[0]["held"]
    # "Too many requests" is free. A lost connection may have been billed, so all of it counts.
    assert [row["cost"] for row in rows if "cost" in row] == [0.0, held, 0.001]
    assert under_test.spent == pytest.approx(held + 0.001)


def test_other_errors_are_not_repeated(tmp_path: Path) -> None:
    calls = 0

    def blocked(body: Any) -> Any:
        nonlocal calls
        calls += 1
        raise LLMError("moderation", 403)

    with pytest.raises(LLMError):
        meter(tmp_path, blocked).send(BODY, "run")
    assert calls == 1


def test_an_error_inside_a_normal_answer_is_tried_again(tmp_path: Path) -> None:
    answers = iter([{"error": {"message": "upstream"}}, reply()])
    assert meter(tmp_path, lambda body: next(answers)).send(BODY, "run")["provider"] == "p"


def test_cost_without_a_bill(tmp_path: Path) -> None:
    under_test = meter(tmp_path, lambda body: reply(None))
    under_test.send(BODY, "run")
    assert under_test.spent == pytest.approx(PRICE["m"].cost(100, 50))


def test_a_call_with_no_highest_cost_is_refused(tmp_path: Path) -> None:
    under_test = meter(tmp_path, lambda body: reply())
    with pytest.raises(StopRun, match="no price"):
        under_test.send({**BODY, "model": "other"}, "run")
    with pytest.raises(StopRun, match="max_tokens"):
        under_test.send({"model": "m", "messages": []}, "run")


def test_only_one_run_may_use_a_folder(tmp_path: Path) -> None:
    first = meter(tmp_path, lambda body: reply())
    with pytest.raises(StopRun, match="already using"):
        meter(tmp_path, lambda body: reply())
    first.close()
    meter(tmp_path, lambda body: reply()).close()


def test_the_local_address_is_secret_and_reports_errors(tmp_path: Path) -> None:
    seen: list[Any] = []

    def upstream(body: Any) -> Any:
        seen.append(body)
        if body["max_tokens"] == 1:
            raise LLMError("blocked", 403)
        return reply()

    under_test = meter(tmp_path, upstream)

    def post(address: str, body: Any) -> int:
        request = urllib.request.Request(address, json.dumps(body).encode(), method="POST")
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return int(response.status)
        except urllib.error.HTTPError as error:
            return error.code

    with serve(under_test) as address:
        assert address.startswith("http://127.0.0.1:")
        named = {**BODY, "user": "a|b#7"}
        assert post(f"{address}/chat/completions", named) == 200
        assert post(f"{address}/chat/completions", {**named, "max_tokens": 1}) == 403
        host = address.split("/", 3)[2]
        assert post(f"http://{host}/v1/chat/completions", named) == 404
    assert len(seen) == 2 and "user" not in seen[0]
    assert under_test.calls("a|b")[0]["step"] == 7
    assert under_test.spent_on("a|") == pytest.approx(0.001)


def test_a_rush_of_calls_is_not_refused(tmp_path: Path) -> None:
    together = threading.Barrier(60)

    def post(number: int) -> int:
        body = json.dumps({**BODY, "user": f"run {number}#0"}).encode()
        together.wait()
        request = urllib.request.Request(f"{address}/chat/completions", body, method="POST")
        with urllib.request.urlopen(request, timeout=20) as response:
            return int(response.status)

    with (
        serve(meter(tmp_path, lambda _: reply(), limit=1000.0)) as address,
        ThreadPoolExecutor(max_workers=60) as pool,
    ):
        assert list(pool.map(post, range(60))) == [200] * 60


def test_the_limit_allows_for_dearer_stored_input(tmp_path: Path) -> None:
    price = Price(1.0, 10.0, write=1.25)
    size = len(json.dumps(BODY).encode()) + 1000
    assert price.most(size, 100) == pytest.approx(price.cost(size, 100) + 0.25 * size / 1e6)
    answers = {"choices": [{"message": {"content": "ok"}}], "usage": None}
    low = Meter(tmp_path / "low", lambda _: answers, {"m": price}, price.cost(size, 100))
    with pytest.raises(StopRun, match="spending limit"):
        low.send(BODY)


def test_cached_input_and_the_full_cost_are_saved(tmp_path: Path) -> None:
    stored = {"cached_tokens": 60, "cache_write_tokens": 30}
    answer = {**reply(0.0002)}
    answer["usage"] = {**answer["usage"], "prompt_tokens_details": stored}
    under_test = meter(tmp_path, lambda _: answer)
    under_test.send(BODY, "a")
    (call,) = under_test.calls("a")
    assert (call["tokens_cached"], call["tokens_written"]) == (60, 30)
    assert call["cost"] == 0.0002 and call["list_cost"] == pytest.approx(0.0006)


def test_a_call_that_goes_elsewhere_or_costs_more_stops_the_run(tmp_path: Path) -> None:
    fine = meter(tmp_path / "a", lambda _: reply(0.0006), expect={"m": "p"})
    fine.send(BODY, "run")
    elsewhere = meter(tmp_path / "b", lambda _: reply(), expect={"m": "q"})
    with pytest.raises(StopRun, match="m ran at p, but the plan says q"):
        elsewhere.send(BODY, "run")
    with pytest.raises(StopRun, match="the plan says q"):  # And nothing more is sent.
        elsewhere.send(BODY, "other")
    dear = meter(tmp_path / "c", lambda _: reply(0.01), expect={"m": "p"})
    with pytest.raises(StopRun, match="cost more than its listed price"):
        dear.send(BODY, "run")
    assert dear.spent == 0.01  # It was paid, so it is counted.


def test_a_refusal_is_saved_with_its_run(tmp_path: Path) -> None:
    inside = {"error": {"code": 400, "message": "thinking block does not match"}}
    choice = {"choices": [{"message": {}, "error": {"code": 400}, "finish_reason": "error"}]}
    for number, answer in enumerate((inside, choice)):
        with pytest.raises(LLMError):
            meter(tmp_path / str(number), lambda _, answer=answer: answer).send(BODY, "a|b")
        row = read_rows(tmp_path / str(number) / "calls.jsonl")[-1]
        assert (row["key"], row["status"], row["cost"]) == ("a|b", 400, 0.0)


def test_a_busy_provider_is_asked_longer_than_a_broken_one(tmp_path: Path) -> None:
    for status, tries in ((429, 8), (503, 4)):
        asked, waited = [], []

        def fail(body: Any, status: int = status, asked: list[int] = asked) -> Any:
            asked.append(1)
            raise LLMError("no", status)

        under_test = Meter(tmp_path / str(status), fail, PRICE, 1.0, sleep=waited.append)
        with pytest.raises(LLMError):
            under_test.send(BODY, "run")
        assert len(asked) == tries and len(waited) == tries - 1 and max(waited) <= 30


def test_a_long_list_of_tool_calls_can_also_reach_the_limit() -> None:
    def call(reason: str, tokens: int) -> dict[str, Any]:
        return {"reply": {"choices": [{"finish_reason": reason}]}, "tokens_out": tokens}

    assert cut_off(call("length", 5), 100) and cut_off(call("tool_calls", 100), 100)
    assert not cut_off(call("tool_calls", 99), 100)


ACCOUNT = "user_2abcDEF345ghiJKL678mnoPQR9"
ORGANISATION = "org-abcDEF345ghiJKL678mnoPQR"


@pytest.mark.parametrize("cut", [False, True], ids=["whole", "cut inside the ID"])
def test_the_account_is_removed_before_an_error_is_saved(tmp_path: Path, cut: bool) -> None:
    """Groq's refusal comes back with the account's ID. People may share their results."""

    raw = json.dumps({"error": {"message": f"Rate limit in organization {ORGANISATION}"}})
    error: dict[str, Any] = {
        "error": {"message": "", "code": 400, "metadata": {"raw": raw}},
        "user_id": ACCOUNT,
    }
    if cut:  # Only the first 300 characters are saved.
        start = len("HTTP 400: ") + json.dumps(error).index(ACCOUNT)
        error["error"]["message"] = "x" * (290 - start)

    class Provider(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            self.rfile.read(int(self.headers["Content-Length"]))
            data = json.dumps(error).encode()
            self.send_response(400)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format: str, *args: Any) -> None:
            del format, args

    provider = HTTPServer(("127.0.0.1", 0), Provider)
    threading.Thread(target=provider.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{provider.server_address[1]}"
    try:
        with pytest.raises(LLMError) as raised:
            meter(tmp_path, openrouter("k", PRICE, {}, address)).send(BODY, "a")
    finally:
        provider.shutdown()
        provider.server_close()
    saved = (tmp_path / "calls.jsonl").read_text()
    assert "HTTP 400" in saved
    for text in (saved, str(raised.value)):
        # A part of an ID counts too.
        assert ACCOUNT[:9] not in text
        assert ORGANISATION[:9] not in text


def test_an_error_inside_a_normal_answer_does_not_name_the_account(tmp_path: Path) -> None:
    answer = {"error": {"code": 403, "message": "no", "user_id": ACCOUNT}}
    with pytest.raises(LLMError, match="user_removed"):
        meter(tmp_path, lambda _: answer).send(BODY, "a")
    assert ACCOUNT not in (tmp_path / "calls.jsonl").read_text()
