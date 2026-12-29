"""Every paid model call goes through a meter: it holds the key, the spending limit and the replies.

The limit is hard. Before a call, the meter sets aside the most that call could cost, and it stops
the run if that does not fit. A run that was cut off can start again without paying twice, because
each reply is on disk before anyone uses it and the same conversation gets the same reply back.

A gateway such as Switchyard makes calls of its own. ``serve`` puts the meter behind a local
address, so those calls are counted too and the gateway never sees the key.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import threading
import time
from collections import defaultdict
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import IO, Any

from claimbench.adapters.llm import DEFAULT_BASE_URL, LLMError, http_transport, refused_call

Json = dict[str, Any]
Upstream = Callable[[Json], Mapping[str, Any]]

BAD_KEY, NO_CREDIT = 401, 402
_BUSY = 429
# The provider refused before any work was done, so nothing is owed.
_FREE_ERRORS = {400, BAD_KEY, NO_CREDIT, 403, 404, 422, _BUSY}
_RETRY = {408, 409, _BUSY}
# Text a provider may add around the request, such as its own tool instructions.
_HIDDEN_TOKENS = 1000
REPORT_TOOL = "submit_report"


class StopRun(RuntimeError):
    """Stop everything now: no more calls may be made. Finished work is saved."""


@dataclass(frozen=True)
class Price:
    """US dollars per million tokens."""

    input: float
    output: float
    write: float = 0.0
    """Input that the provider stores to read again later. Some charge more for it."""
    read: float = 0.0
    """Input that the provider had stored. Zero if it has no such price."""

    def fits(self, highest: Price) -> bool:
        return (
            self.input <= highest.input
            and self.output <= highest.output
            and self.most(1, 0) <= highest.most(1, 0)
        )

    def most(self, tokens_in: float, tokens_out: float) -> float:
        """The highest cost of a call. All of its input could be stored."""

        return (tokens_in * max(self.input, self.write) + tokens_out * self.output) / 1e6

    def cost(self, tokens_in: float, tokens_out: float) -> float:
        return (tokens_in * self.input + tokens_out * self.output) / 1e6


@dataclass
class _Saved:
    digest: str
    reply: Json | None
    """None if the provider refused the model's broken tool call. Then ``error`` says why."""
    error: str = ""


class Meter:
    """Send chat requests under one spending limit. Safe to share between threads."""

    def __init__(
        self,
        folder: Path,
        upstream: Upstream,
        prices: Mapping[str, Price],
        limit_usd: float,
        *,
        attempts: int = 4,
        busy_attempts: int = 8,
        sleep: Callable[[float], None] = time.sleep,
        expect: Mapping[str, str] | None = None,
    ) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        self._upstream = upstream
        self._prices = prices
        self._attempts = attempts
        self._busy_attempts = max(attempts, busy_attempts)
        self._sleep = sleep
        self._expect = dict(expect or {})
        self._lock = threading.Lock()
        self._settled = threading.Condition(self._lock)
        self._saved: dict[str, list[_Saved]] = defaultdict(list)
        self._next: dict[str, int] = defaultdict(int)
        self._ledger: dict[str, list[Json]] = defaultdict(list)
        self._canned: dict[str, Json] = {}
        self._held: dict[str, float] = {}
        self.limit_usd = limit_usd
        self.spent = 0.0
        self.stopped: str | None = None
        self._file = _open_alone(folder / "calls.jsonl")
        self._load(folder / "calls.jsonl")

    # --- One conversation -----------------------------------------------------------------------

    def begin(self, key: str) -> None:
        """Start a conversation from its first call. Saved replies are used again, for free."""

        with self._lock:
            self._next[key] = 0

    def can(self, key: str, reply: Mapping[str, Any]) -> None:
        """Answer this key with a saved reply and no charge."""

        with self._lock:
            self._canned[key] = dict(reply)

    def send(self, body: Mapping[str, Any], key: str = "", step: int = 0) -> Json:
        """The model's reply. ``step`` is how many actions the agent had taken when it asked."""

        digest = _digest(body)
        if not key:  # A gateway's own question. The same question gets the same answer.
            key = f"gateway|{digest[:16]}"
            self.begin(key)
        with self._lock:
            if key in self._canned:
                return self._canned[key]
            saved, at = self._saved[key], self._next[key]
            if at < len(saved):
                if saved[at].digest != digest:
                    self.stopped = (
                        f"the saved conversation {key!r} no longer matches this version. "
                        "Use a new results folder"
                    )
                    raise StopRun(self.stopped)
                self._next[key] += 1
                again = saved[at]
                if again.reply is None:
                    raise LLMError(again.error, 400)
                return again.reply
        return self._pay(body, key, step, digest)

    def calls(self, key: str) -> list[Json]:
        """What each paid call of a conversation cost, in order, with any report it contained."""

        with self._lock:
            return list(self._ledger[key])

    def replies(self, about: str) -> list[Json]:
        """Every paid reply in conversations whose key has this part, such as a model's name."""

        with self._lock:
            found = [rows for key, rows in self._ledger.items() if about in key.split("|")]
            return [row["reply"] for rows in found for row in rows]

    def spent_on(self, prefix: str) -> float:
        with self._lock:
            return sum(
                float(row["cost"])
                for key, rows in self._ledger.items()
                if key.startswith(prefix)
                for row in rows
            )

    def close(self) -> None:
        self._file.close()

    # --- Paying ---------------------------------------------------------------------------------

    def _pay(self, body: Mapping[str, Any], key: str, step: int, digest: str) -> Json:
        price = self._prices.get(str(body.get("model")))
        if price is None:
            raise StopRun(f"no price is known for {body.get('model')!r}, so its cost has no limit")
        # A token is at least one byte, so this cannot be too low.
        most = price.most(
            len(json.dumps(body).encode()) + _HIDDEN_TOKENS, int(body.get("max_tokens") or 0)
        )
        if not body.get("max_tokens"):
            raise StopRun("a request without max_tokens has no highest cost")
        for attempt in range(self._busy_attempts):
            call = self._hold(key, most)
            started = time.monotonic()
            try:
                reply = dict(self._upstream(dict(body)))
                _refuse_errors(reply)
            except LLMError as error:
                status = error.status
                # A failed call may still be billed. Without a clear refusal, count all of it.
                cost = 0.0 if status in _FREE_ERRORS else most
                failed: Json = {"key": key, "status": status, "error": str(error)[:300]}
                refused = LLMError(failed["error"], status)
                if refused_call(refused):
                    # The conversation goes on after this, so a second start must see the same.
                    self._settle(call, cost, **failed, step=step, digest=digest)
                    raise refused from error
                self._settle(call, cost, **failed)
                if status in {BAD_KEY, NO_CREDIT}:
                    self._stop(
                        "the provider rejected the API key"
                        if status == BAD_KEY
                        else "the account or key has no credit left"
                    )
                retryable = status is None or status in _RETRY or status >= 500
                # "Too many requests" is free, and a model may have only one place to go.
                allowed = self._busy_attempts if status == _BUSY else self._attempts
                if not retryable or attempt + 1 >= allowed:
                    raise
                self._sleep(min(30.0, 2.0 * 2**attempt))
                continue
            self._keep(call, key, step, digest, body, reply, started, price, most)
            self._check(str(body["model"]), reply, price)
            return reply
        raise AssertionError("unreachable")

    def _hold(self, key: str, most: float) -> str:
        with self._settled:
            # Others may have set aside more than they will use, so wait for them before giving up.
            self._settled.wait_for(
                lambda: (
                    self.stopped
                    or not self._held
                    or self.spent + sum(self._held.values()) + most <= self.limit_usd
                )
            )
            if self.stopped:
                raise StopRun(self.stopped)
            if self.spent + most > self.limit_usd:
                self.stopped = (
                    f"the spending limit of {dollars(self.limit_usd)} is reached "
                    f"(${self.spent:.4f} spent, and the next call could cost ${most:.4f})"
                )
                self._settled.notify_all()
                raise StopRun(self.stopped)
            call = secrets.token_hex(6)
            self._held[call] = most
            # Written before the call: if the computer stops now, this money counts as spent.
            self._write({"call": call, "key": key, "held": most})
            return call

    def _settle(self, call: str, cost: float, **extra: Any) -> None:
        with self._settled:
            self._held.pop(call)
            self._settled.notify_all()
            self.spent += cost
            row = {"call": call, "cost": cost, **extra}
            self._write(row)
            if "digest" in row:
                self._remember(row)
                self._next[row["key"]] += 1

    def _keep(
        self,
        call: str,
        key: str,
        step: int,
        digest: str,
        body: Mapping[str, Any],
        reply: Json,
        started: float,
        price: Price,
        most: float,
    ) -> Json:
        usage = reply.get("usage") or {}
        tokens = (int(usage.get("prompt_tokens") or 0), int(usage.get("completion_tokens") or 0))
        stored = usage.get("prompt_tokens_details") or {}
        cost = usage.get("cost")
        if cost is None:
            cost = price.cost(*tokens) if any(tokens) else most
        row: Json = {
            "key": key,
            "step": step,
            "digest": digest,
            "cost": float(cost),
            "tokens_in": tokens[0],
            "tokens_out": tokens[1],
            "tokens_cached": int(stored.get("cached_tokens") or 0),
            "tokens_written": int(stored.get("cache_write_tokens") or 0),
            "list_cost": price.cost(*tokens),
            "seconds": round(time.monotonic() - started, 3),
            "provider": reply.get("provider"),
            "reply": reply,
        }
        if any(name == REPORT_TOOL for name, _ in tool_calls(reply)):
            row["request"] = {k: body[k] for k in ("model", "messages", "tools") if k in body}
        with self._settled:
            self._held.pop(call)
            self._settled.notify_all()
            self.spent += row["cost"]
            self._write({"call": call, **row})
            self._remember(row)
            self._next[key] += 1
        return reply

    def _check(self, model: str, reply: Json, price: Price) -> None:
        """Stop if a call went to another provider than planned, or cost more than its price."""

        provider, usage = reply.get("provider"), reply.get("usage") or {}
        tokens = (int(usage.get("prompt_tokens") or 0), int(usage.get("completion_tokens") or 0))
        planned = self._expect.get(model)
        if planned and provider != planned:
            self._stop(f"{model} ran at {provider}, but the plan says {planned}")
        if planned and float(usage.get("cost") or 0) > 1.02 * price.most(*tokens):
            self._stop(f"{model} at {provider} cost more than its listed price")

    def _stop(self, why: str) -> None:
        with self._settled:
            self.stopped = self.stopped or why
            self._settled.notify_all()
        raise StopRun(why)

    # --- Disk -----------------------------------------------------------------------------------

    def _write(self, row: Json) -> None:
        self._file.write(json.dumps(row, separators=(",", ":")) + "\n")
        self._file.flush()
        os.fsync(self._file.fileno())

    def _remember(self, row: Json) -> None:
        saved = _Saved(row["digest"], row.get("reply"), row.get("error", ""))
        self._saved[row["key"]].append(saved)
        if saved.reply is not None:
            self._ledger[row["key"]].append(row)

    def _load(self, path: Path) -> None:
        open_calls: dict[str, float] = {}
        for row in read_rows(path):
            if "held" in row:
                open_calls[row["call"]] = float(row["held"])
                continue
            open_calls.pop(row["call"], None)
            self.spent += float(row["cost"])
            if "digest" in row:
                self._remember(row)
        self.spent += sum(open_calls.values())


def spent_in(folder: Path) -> float:
    """What the runs in a results folder cost. A call that never came back counts in full."""

    path = folder / "calls.jsonl"
    if not path.is_file():
        raise StopRun(f"{path} is missing, so its cost cannot be counted against the limit")
    # Each call first has a row with the most it can cost, then one with its real cost.
    cost = {
        row["call"]: float(row["held"] if "held" in row else row["cost"]) for row in read_rows(path)
    }
    return sum(cost.values())


def dollars(amount: float) -> str:
    """Two decimals, or four for amounts under ten cents."""

    return f"${amount:.2f}" if amount >= 0.1 else f"${amount:.4f}"


def read_rows(path: Path) -> list[Json]:
    """The rows of a JSONL file. A last line that was cut off by a crash is left out."""

    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines() if text.endswith("\n") else text.splitlines()[:-1]
    return [json.loads(line) for line in lines]


def tool_calls(reply: Mapping[str, Any]) -> list[tuple[str, str]]:
    """Name and raw arguments of each tool call in a chat reply."""

    message = (reply.get("choices") or [{}])[0].get("message") or {}
    functions = [call.get("function") or {} for call in message.get("tool_calls") or []]
    return [(str(f.get("name")), str(f.get("arguments") or "")) for f in functions]


def _refuse_errors(reply: Json) -> None:
    """OpenRouter can report a provider's error inside a normal answer."""

    choices = reply.get("choices") or [{}]
    error = reply.get("error") or choices[0].get("error")
    if error or not reply.get("choices"):
        code = error.get("code") if isinstance(error, dict) else None
        status = code if isinstance(code, int) else 502
        raise LLMError(f"model error: {json.dumps(error or reply)[:300]}", status)


def cut_off(call: Mapping[str, Any], max_tokens: int) -> bool:
    """True if a saved answer reached the length limit, so its end is missing.

    A provider may say "tool_calls" instead of "length" if the end was a long list of them.
    """

    ended = call["reply"]["choices"][0].get("finish_reason")
    return ended == "length" or int(call["tokens_out"]) >= max_tokens


def openrouter(
    api_key: str,
    prices: Mapping[str, Price],
    only: Mapping[str, Sequence[str]],
    base_url: str = DEFAULT_BASE_URL,
) -> Upstream:
    """Calls OpenRouter, or a compatible API. The provider may not charge more than our prices.

    It uses the normal service: no cheaper and slower one, and no faster and dearer one.

    ``only`` names the providers that may serve each model (see ``claimbench.providers``).
    """

    transport = http_transport(timeout=180.0, retries=0)
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/sriram369/claimbench",
        "X-Title": "ClaimBench",
    }

    def call(body: Json) -> Mapping[str, Any]:
        price = prices[body["model"]]
        if base_url == DEFAULT_BASE_URL:
            limit = {"prompt": price.input, "completion": price.output}
            route = {"max_price": limit, "only": list(only[body["model"]])}
            route |= body.get("provider") or {}
            body = {**body, "provider": route, "service_tier": "default"}
        return transport(f"{base_url.rstrip('/')}/chat/completions", headers, body)

    return call


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    # How many calls may wait to be picked up. With the usual 5, a small rush is refused.
    request_queue_size = 128


@contextmanager
def serve(meter: Meter) -> Iterator[str]:
    """A local address that behaves like a model provider. Requests name their run in ``user``."""

    # Other programs on this computer could find the port, but not the secret in the path.
    path = f"/{secrets.token_urlsafe(16)}/v1"

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_POST(self) -> None:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path != f"{path}/chat/completions":
                self._answer(404, {"error": {"message": "unknown address"}})
                return
            key, _, step = str(body.pop("user", "")).rpartition("#")
            try:
                self._answer(200, meter.send(body, key, int(step or 0)))
            except StopRun as stop:
                self._answer(NO_CREDIT, {"error": {"message": str(stop)}})
            except LLMError as error:
                self._answer(error.status or 502, {"error": {"message": str(error)}})

        def _answer(self, status: int, payload: Mapping[str, Any]) -> None:
            data = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format: str, *args: Any) -> None:
            del format, args

    server = _Server(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}{path}"
    finally:
        server.shutdown()
        server.server_close()


def _digest(body: Mapping[str, Any]) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def _open_alone(path: Path) -> IO[str]:
    """Open for appending, and refuse if another run is using the same folder."""

    handle = path.open("a", encoding="utf-8")
    try:
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)  # type: ignore[attr-defined,unused-ignore]
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        raise StopRun(f"another run is already using {path.parent}") from None
    drop_cut_line(path)
    return handle


def drop_cut_line(path: Path) -> None:
    """Remove a last line that a crash cut off, so that new rows start on their own line."""

    rows = path.read_bytes() if path.is_file() else b""
    if rows and not rows.endswith(b"\n"):
        os.truncate(path, rows.rfind(b"\n") + 1)
