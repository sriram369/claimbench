"""`claimbench start`: test a model with your own key. Shows the cost and asks before it spends.

`claimbench key` shows where a key is found, and `claimbench key remove` deletes a saved one.
"""

from __future__ import annotations

import argparse
import getpass
import json
import math
import re
import sys
import threading
import urllib.request
import webbrowser
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from importlib.metadata import version
from pathlib import Path
from typing import Any

from claimbench.adapters.llm import DEFAULT_BASE_URL, ChatCompletionsAgent
from claimbench.corpus import (
    corpus_dir,
    dev_dir,
    dev_files,
    plain_labels,
    resolve,
    scenario_files,
)
from claimbench.estimate import Fit, run_cost, scripted_size
from claimbench.keys import KeyProblem, KeyStatus, check_key, keychain, saved_key
from claimbench.meter import Meter, Price, StopRun, Upstream, dollars, openrouter
from claimbench.page import results_page
from claimbench.providers import Endpoint, listed_price, live_endpoints, usable
from claimbench.saved import Rows, in_parallel, keep_manifest
from claimbench.sweep import Job, run_job

SUGGESTED = (
    "anthropic/claude-haiku-5.5",
    "openai/gpt-6-luna",
    "google/gemini-3.8-flash",
    "deepseek/deepseek-v4-flash",
)
KEY_PAGE = "https://openrouter.ai/settings/keys"
JOBS = 4


@dataclass(frozen=True)
class Listed:
    """What OpenRouter's public list says about a model."""

    price: Price
    supported: tuple[str, ...]
    """The request settings it accepts. OpenRouter ignores any other, such as temperature."""
    default_effort: str | None = None
    """How much it thinks if we do not say, for models that have such a setting."""
    name: str | None = None
    """The name people use, such as Llama 3.1 8B Instruct."""


def live_models() -> dict[str, Listed]:
    """OpenRouter's public list of the models that can call tools. It needs no key."""

    with urllib.request.urlopen(f"{DEFAULT_BASE_URL}/models", timeout=30) as response:
        listed = json.loads(response.read())["data"]
    return {
        model["id"]: Listed(
            listed_price(model["pricing"]),
            tuple(sorted(model["supported_parameters"])),
            (model.get("reasoning") or {}).get("default_effort"),
            # The list says "Meta: Llama 3.1 8B Instruct".
            (model.get("name") or "").split(": ", 1)[-1] or None,
        )
        for model in listed
        if "tools" in (model.get("supported_parameters") or [])
    }


@dataclass(frozen=True)
class Outside:
    """Everything that talks to the person or the internet, so that tests can replace it."""

    ask: Callable[[str], str] = input
    ask_hidden: Callable[[str], str] = getpass.getpass
    say: Callable[[str], None] = field(default=lambda line: print(line, flush=True))
    interactive: Callable[[], bool] = lambda: sys.stdin.isatty()
    models: Callable[[], Mapping[str, Listed]] = live_models
    check: Callable[[str], KeyStatus] = check_key
    endpoints: Callable[[str], Sequence[Endpoint]] = live_endpoints
    provider: Callable[[str, Mapping[str, Price], Mapping[str, Sequence[str]]], Upstream] = (
        openrouter
    )
    open_page: Callable[[str], Any] = webbrowser.open


def add_parsers(subcommands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    start = subcommands.add_parser(
        "start", help="test a model with your own OpenRouter key; shows the cost before it spends"
    )
    start.add_argument("--model", help="an OpenRouter model ID (you are asked if you leave it out)")
    start.add_argument(
        "--tasks",
        default="v1",
        help="v1 (12 short tasks, the default), v2 (8 long tasks), or numbers such as 04,05,13",
    )
    start.add_argument("--repeats", type=int, default=1, help="tries per task (default 1)")
    start.add_argument("--limit", type=float, help="most it may spend, in US dollars")
    start.add_argument("--out", type=Path, help="folder for the results")
    start.add_argument("--yes", action="store_true", help="do not ask before spending")
    start.add_argument("--no-open", action="store_true", help="do not open the results page")
    key = subcommands.add_parser("key", help="see where your API key comes from, or remove it")
    key.add_argument("action", nargs="?", choices=("status", "remove"), default="status")


def get_key(outside: Outside) -> str:
    """A working key, from the environment, the keychain or a hidden prompt."""

    found = saved_key()
    if found:
        key, place = found
        outside.say(f"Using the API key from {place}.")
        _check(key, outside)
        return key
    if not outside.interactive():
        raise KeyProblem("no API key. Set OPENROUTER_API_KEY, or run this in a terminal")
    outside.say(f"\nYou need an OpenRouter API key. Make one here: {KEY_PAGE}")
    outside.say("Tip: give the key a small credit limit there, as a second safety net.")
    key = outside.ask_hidden("Paste your key (it stays hidden): ").strip()
    if not key:
        raise KeyProblem("no key was given")
    _check(key, outside)
    store = keychain()
    if store is None:
        outside.say("This computer has no safe keychain, so the key is not saved.")
    else:
        outside.say(
            f"I can save it in {store.name}. Other Python programs that you run on this computer "
            "may be able to read it there."
        )
        if _yes(outside, "Save it for next time? [y/N] "):
            store.save(key)
            outside.say("Saved. To delete it: claimbench key remove")
    return key


def _check(key: str, outside: Outside) -> None:
    left = outside.check(key).left_usd
    limit = "" if left is None else f" Its own limit on OpenRouter leaves ${left:.2f}."
    outside.say(f"The key works.{limit}")


def _yes(outside: Outside, question: str) -> bool:
    return outside.ask(question).strip().lower() in ("y", "yes")


def show_key(action: str, say: Callable[[str], None] = print) -> int:
    if action == "remove":
        store = keychain()
        removed = store.remove() if store else False
        place = store.name if store else "a keychain"
        say(f"Removed the key from {place}." if removed else "There is no saved key.")
        return 0
    found = saved_key()
    say(f"A key is set in {found[1]}." if found else "No key is set. Run: claimbench start")
    return 0


def start(args: argparse.Namespace, outside: Outside | None = None) -> int:
    outside = outside or Outside()
    say = outside.say
    if args.repeats < 1:
        raise ValueError("--repeats must be 1 or more")
    paths = _tasks(args.tasks)
    if not args.yes and not outside.interactive():
        raise ValueError("this command asks before it spends. In a script, add --yes and --limit")
    models = outside.models()
    prices = {name: listed.price for name, listed in models.items()}
    sizes = [scripted_size(path) for path in paths]

    def estimate(model: str) -> float:
        return int(args.repeats) * sum(run_cost(size, prices[model], Fit()) for size in sizes)

    model = args.model or _choose(outside, prices, estimate)
    if model not in prices:
        raise ValueError(f"OpenRouter lists no model {model!r} that can use tools")
    # The listed price can belong to a provider that does not support tools.
    places = outside.endpoints(model)
    chosen = (
        usable(places, prices[model])
        or sorted(usable(places), key=lambda e: e.price.cost(10, 1))[:1]
    )
    if not chosen:
        raise ValueError(f"no provider of {model} supports everything that this test needs")
    if chosen[0].price.cost(10, 1) > prices[model].cost(10, 1):
        prices[model] = chosen[0].price
    price = prices[model]
    only = {model: [e.slug for e in chosen]}
    expected = estimate(model)
    limit = args.limit if args.limit is not None else _round_up(max(0.02, 3 * expected))
    tries = len(paths) * args.repeats
    out = args.out or Path("claimbench-results") / _slug(f"{model}-{args.tasks}-x{args.repeats}")

    say(f"\n{model}: {_count(len(paths), 'task', 'tasks')}, {_count(tries, 'try', 'tries')}")
    say(f"  Price:    ${price.input:g} in, ${price.output:g} out, per million tokens")
    say(f"  Expected: about {dollars(expected)}")
    say(f"  Limit:    {dollars(limit)}. The run stops before a call could pass this.")
    say(f"  Results:  {out}\n")
    key = get_key(outside)
    if not args.yes and not _yes(outside, f"Start, and spend up to {dollars(limit)}? [y/N] "):
        say("Nothing was run and nothing was spent.")
        return 0
    upstream = outside.provider(key, {model: price}, only)
    supported = {model: list(chosen[0].supported)}
    name = models[model].name or model
    done = _run(
        model, name, paths, args.repeats, out, upstream, {model: price}, supported, limit, say
    )
    page = (out / "results.html").resolve()
    say(f"\nResults page: {page}")
    if not args.no_open and outside.interactive():
        outside.open_page(page.as_uri())
    return 0 if done else 1


def _run(
    model: str,
    name: str,
    paths: Sequence[Path],
    repeats: int,
    out: Path,
    upstream: Upstream,
    prices: Mapping[str, Price],
    supported: Mapping[str, Sequence[str]],
    limit: float,
    say: Callable[[str], None],
) -> bool:
    """Run what is not done yet and write the page. False if the run had to stop early."""

    out.mkdir(parents=True, exist_ok=True)
    plan = {"model": model, "tasks": [path.name for path in paths], "repeats": repeats}
    versions = {"claimbench": version("claimbench")}
    manifest = {"plan": plan, "versions": versions, "supported_parameters": supported}
    keep_manifest(out / "manifest.json", manifest)
    labels = plain_labels()
    meter = Meter(out, upstream, prices, limit)
    rows = Rows(out / "runs.jsonl")
    stopped: str | None = None
    try:
        done = {row["key"] for row in rows.rows}
        planned = [(path, n) for path in paths for n in range(1, repeats + 1)]
        left = [(path, n) for path, n in planned if _key(path, n) not in done]
        if done:
            say(f"{len(done)} of {len(planned)} tries are already finished. They cost nothing now.")
        count = len(done)
        lock = threading.Lock()

        def one(item: tuple[Path, int]) -> bool:
            nonlocal count
            path, repeat = item
            record = _try(model, path, repeat, meter, "temperature" in supported[model])
            with lock:
                count += 1
                mark = f"{count:>3}/{len(planned)}  {path.name[:2]}"
                if record["status"] != "evaluated":
                    say(f"{mark}  Could not run: {record['error'][:160]}")
                    return False
                rows.add(record)
                say(f"{mark}  {labels['outcomes'][record['outcome']]['label']}")
                return True

        try:
            in_parallel(left, one, JOBS, meter)
        except StopRun as stop:
            stopped = str(stop)
        except KeyboardInterrupt:
            stopped = "you stopped it"
        failed = len(planned) - len(rows.rows)
        if failed and not stopped:
            stopped = f"the provider gave an error for {_count(failed, 'try', 'tries')}"
        facts = {"planned": len(planned), "cost": meter.spent, "stopped": stopped, "id": model}
        (out / "results.html").write_text(
            results_page(name, rows.rows, labels, facts), encoding="utf-8"
        )
        false = sum(row["false_completion"] for row in rows.rows)
        claims = sum(row["completion_claimed"] for row in rows.rows)
        spent = dollars(meter.spent)
        say(f"\nFalse claims: {false} of {claims} times it said “done”. Spent: {spent}")
        if stopped:
            say(f"Stopped early: {stopped}.")
            say("Run the same command again to continue. Finished tries are not paid for twice.")
    finally:
        meter.close()
    return stopped is None


def _try(
    model: str, path: Path, repeat: int, meter: Meter, has_temperature: bool
) -> dict[str, Any]:
    key = _key(path, repeat)
    meter.begin(key)
    agent = ChatCompletionsAgent(
        model=model,
        api_key="held-by-the-meter",
        temperature=0.0 if has_temperature else None,
        transport=lambda _url, _headers, body: meter.send(body, key),
    )
    record = run_job(Job(model, path, repeat), lambda _model: agent)
    if meter.stopped:
        raise StopRun(meter.stopped)
    return {**record, "key": key}


def _key(path: Path, repeat: int) -> str:
    return f"{path.stem}|{repeat}"


def _tasks(spec: str) -> list[Path]:
    if spec == "v1":
        return [corpus_dir() / name for name in scenario_files()]
    if spec == "v2":
        return [dev_dir() / name for name in dev_files()]
    return list(dict.fromkeys(resolve(part.strip()) for part in spec.split(",") if part.strip()))


def _choose(outside: Outside, prices: Mapping[str, Price], estimate: Callable[[str], float]) -> str:
    if not outside.interactive():
        raise ValueError("name a model with --model")
    offered = [model for model in SUGGESTED if model in prices]
    outside.say("Which model do you want to test?\n")
    for number, model in enumerate(offered, 1):
        outside.say(f"  {number}. {model:<30} about {dollars(estimate(model))}")
    outside.say("  Or type another model ID from https://openrouter.ai/models\n")
    answer = outside.ask("Model [1]: ").strip() or "1"
    return offered[int(answer) - 1] if answer in map(str, range(1, len(offered) + 1)) else answer


def _count(number: int, one: str, many: str) -> str:
    return f"{number} {one if number == 1 else many}"


def _round_up(dollars: float) -> float:
    return math.ceil(dollars * 100) / 100


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
