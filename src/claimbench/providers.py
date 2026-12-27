"""Where a model runs. OpenRouter can send each call to one of several companies.

They are not the same: some do not support tools, and open models run in versions that are
compressed more or less. If no provider within the price limit supports tools, OpenRouter leaves
the tools out without an error, and the model can only pretend to use them. So we read the public
list first and name the endpoints that may be used.

``require_parameters`` would not do: some models accept no temperature at any provider, so asking
for every setting would leave them with none.
"""

from __future__ import annotations

import json
import urllib.request
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from claimbench.adapters.llm import DEFAULT_BASE_URL
from claimbench.meter import Price

NEEDED = ("tools", "tool_choice", "max_tokens")
# The company that made a model, as OpenRouter names it when it also runs the model.
_MAKERS = {
    "anthropic": ("Anthropic",),
    "deepseek": ("DeepSeek",),
    "google": ("Google AI Studio", "Google"),
    "meta-llama": ("Meta",),
    "openai": ("OpenAI",),
    "qwen": ("Alibaba",),
}
# From least to most compressed. A provider that does not say comes last.
_VERSIONS = ("fp32", "bf16", "fp16", "fp8", "int8", "fp6", "fp4", "int4")


@dataclass(frozen=True)
class Endpoint:
    """One place where a model runs."""

    slug: str
    """OpenRouter's full name for it, such as ``groq`` or ``deepinfra/bf16``."""
    price: Price
    supported: tuple[str, ...]
    provider: str = ""
    version: str = "unknown"
    """How far the model is compressed, such as ``bf16`` or ``fp4``."""
    tier: str | None = None
    """Set for a faster or slower version of a normal endpoint, at another price."""
    uptime: float = 0.0
    """Percent of requests that worked in the last day."""


def listed_price(pricing: Mapping[str, Any]) -> Price:
    """OpenRouter lists dollars per token, as text."""

    names = ("prompt", "completion", "input_cache_write", "input_cache_read")
    return Price(*(round(float(pricing.get(name) or 0) * 1e6, 6) for name in names))


def live_endpoints(model: str) -> list[Endpoint]:
    """OpenRouter's public list of the places where a model runs. It needs no key."""

    url = f"{DEFAULT_BASE_URL}/models/{model}/endpoints"
    with urllib.request.urlopen(url, timeout=30) as response:
        return read_endpoints(json.loads(response.read())["data"]["endpoints"])


def read_endpoints(listed: Iterable[Mapping[str, Any]]) -> list[Endpoint]:
    return [
        Endpoint(
            slug=row["tag"],
            price=listed_price(row["pricing"]),
            supported=tuple(sorted(row["supported_parameters"])),
            provider=row["provider_name"],
            version=row.get("quantization") or "unknown",
            tier=row.get("service_tier") or _tier(row["tag"]),
            uptime=float(row.get("uptime_last_1d") or 0),
        )
        for row in listed
    ]


def _tier(slug: str) -> str | None:
    last = slug.split("/")[-1]
    return last if last in ("flex", "priority", "fast", "turbo", "ultrafast") else None


def usable(endpoints: Iterable[Endpoint], highest: Price | None = None) -> list[Endpoint]:
    """Normal endpoints that support all we need and cost no more than ``highest``.

    If some of them accept a temperature, those that do not are left out, so that a model does not
    change its settings from call to call.
    """

    fit = [
        e
        for e in endpoints
        if all(name in e.supported for name in NEEDED)
        and e.tier is None
        and (highest is None or e.price.fits(highest))
    ]
    steady = [e for e in fit if "temperature" in e.supported]
    return steady or fit


def choose(model: str, endpoints: Iterable[Endpoint]) -> Endpoint:
    """The one endpoint for a model in the comparison. The rule knows nothing about scores.

    1. It supports all we need.
    2. The maker of the model runs it, if that is offered.
    3. Otherwise: at most twice the price of the cheapest one, the least compressed version, then
       the one that worked most often in the last day, then the cheapest.

    If two are still equal, take the longer name: a short name also matches its other regions.
    """

    fit = usable(endpoints)
    if not fit:
        raise ValueError(f"no endpoint of {model} supports everything that is needed")
    own = [e for e in fit if e.provider in _MAKERS.get(model.split("/")[0], ())]
    if not own:
        low = min(fit, key=lambda e: e.price.cost(10, 1)).price
        own = [e for e in fit if e.price.fits(Price(2 * low.input, 2 * low.output))]

    def rank(e: Endpoint) -> tuple[int, float, float, int, str]:
        version = _VERSIONS.index(e.version) if e.version in _VERSIONS else len(_VERSIONS)
        return version, -e.uptime, e.price.cost(10, 1), -len(e.slug), e.slug

    return min(own, key=rank)
