"""One fixed place per model, chosen by a rule that knows nothing about scores."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from claimbench.compare.runner import Plan
from claimbench.meter import Price, openrouter
from claimbench.providers import Endpoint, choose, live_endpoints, read_endpoints, usable

ROOT = Path(__file__).parents[2]
ALL = ("max_tokens", "temperature", "tool_choice", "tools")


def place(slug: str, cost: float = 1.0, supported: tuple[str, ...] = ALL) -> Endpoint:
    return Endpoint(slug, Price(cost, cost), supported)


def slugs(*places: Endpoint, **options: Any) -> list[str]:
    return [e.slug for e in usable(places, **options)]


def test_a_cheap_provider_without_tools_is_never_used() -> None:
    cheap = place("cheap", 0.1, ("max_tokens", "temperature"))
    assert slugs(cheap, place("dear")) == ["dear"]
    assert slugs(cheap, place("dear"), highest=Price(0.5, 0.5)) == []


def test_other_speeds_are_left_out() -> None:
    flex = Endpoint("good/fp4/flex", Price(1, 1), ALL, tier="flex")
    assert slugs(place("good/fp4"), flex) == ["good/fp4"]


def test_the_rule_for_the_one_place() -> None:
    def at(slug: str, cost: float, version: str, uptime: float = 99.0, provider: str = "x") -> Any:
        return Endpoint(slug, Price(cost, cost), ALL, provider, version, uptime=uptime)

    small, exact, dear = at("a/fp4", 1, "fp4"), at("b/bf16", 1.9, "bf16"), at("c/fp32", 9, "fp32")
    # The most exact one within twice the lowest price, not the cheapest.
    assert choose("maker/m", [small, exact, dear]) == exact
    # But if we know what the maker released, the one closest to that.
    assert choose("openai/gpt-oss-20b", [small, exact, dear]) == small
    assert choose("meta-llama/llama-3.1-8b-instruct", [small, exact, dear]) == exact
    # Not one that failed in our own paid checks. Another model may still use it.
    failed = at("darkbloom/fp4", 0.9, "fp4", provider="Darkbloom")
    assert choose("openai/gpt-oss-20b", [failed, small]) == small
    assert choose("maker/m", [failed, small]) == failed
    # Among equal versions, the one that worked most often.
    better = at("d/bf16", 2, "bf16", 99.9)
    assert choose("maker/m", [small, exact, better]) == better
    # The maker's own, if it is offered, also when others are cheaper or say more.
    own = at("openai", 5, "unknown", 60, "OpenAI")
    assert choose("openai/m", [small, exact, own]) == own
    # Never one without tools.
    toolless = Endpoint("e", Price(0.1, 0.1), ("max_tokens",), "OpenAI", "fp32")
    assert choose("openai/m", [toolless, small]) == small
    with pytest.raises(ValueError, match="no endpoint of openai/m"):
        choose("openai/m", [toolless])


def test_the_plans_use_what_the_rule_chose_from_the_saved_list() -> None:
    saved = json.loads((ROOT / "docs/research/v2-endpoints.json").read_text())["models"]
    already_run = {"smoke.json", "smoke-switchyard.json"}  # Before the rule was corrected.
    for path in sorted((ROOT / "comparison").glob("*.json")):
        if path.name in already_run:
            continue
        plan = Plan.load(path)
        for model in plan.used_models():
            chosen = choose(model, read_endpoints(saved[model]["endpoints"]))
            planned = plan.settings[model]
            assert planned.endpoint == chosen.slug, (path.name, model)
            assert plan.prices[model] == chosen.price
            assert (planned.temperature is None) == ("temperature" not in chosen.supported)
            assert planned.effort == (saved[model]["reasoning"] or {}).get("default_effort")
            assert plan.max_tokens == 8192


def test_temperature_is_needed_only_if_some_provider_has_it() -> None:
    without = tuple(name for name in ALL if name != "temperature")
    assert slugs(place("a"), place("b", supported=without)) == ["a"]
    assert slugs(place("b", supported=without)) == ["b"]


def test_the_live_list_and_the_request(monkeypatch: pytest.MonkeyPatch) -> None:
    listed = {
        "tag": "groq",
        "pricing": {
            "prompt": "0.00000005",
            "completion": "0.00000008",
            "input_cache_read": "0.000000025",
        },
        "supported_parameters": list(reversed(ALL)),
        "provider_name": "Groq",
    }

    class Answer:
        def __enter__(self) -> Answer:
            return self

        def __exit__(self, *_: object) -> None: ...

        def read(self) -> bytes:
            return json.dumps({"data": {"endpoints": [listed]}}).encode()

    monkeypatch.setattr("urllib.request.urlopen", lambda *_, **__: Answer())
    (found,) = live_endpoints("a/b")
    assert (found.slug, found.supported) == ("groq", ALL)
    assert (found.price.input, found.price.output) == pytest.approx((0.05, 0.08))
    assert (found.price.read, found.price.write) == (0.025, 0)

    sent: list[Any] = []
    monkeypatch.setattr(
        "claimbench.meter.http_transport", lambda **_: lambda url, headers, body: sent.append(body)
    )
    openrouter("key", {"a/b": Price(0.05, 0.08)}, {"a/b": ["groq"]})({"model": "a/b"})
    limit = {"prompt": 0.05, "completion": 0.08}
    assert sent[0]["provider"] == {"max_price": limit, "only": ["groq"]}
    assert sent[0]["service_tier"] == "default"
