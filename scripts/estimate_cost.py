"""What would a v2 run cost? An estimate from scripted conversations. It calls no model.

1. Send v1's saved conversations through the live adapter again and count the characters. The
   sweep saved the tokens each provider reported, so this gives characters per token per model.
2. Send the v2 scripted agents through the same adapter and count the same way.
3. Multiply by the listed prices.

usage: python scripts/estimate_cost.py docs/research/v2-prices.json docs/research/v2-cost.json
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import fmean
from typing import Any

from claimbench.estimate import measure, scripted_size

ROOT = Path(__file__).parents[1]
SWEEP = ROOT / "results" / "2026-12-09" / "runs.jsonl"
COUNTED = ("sent", "received", "model_calls")
SETS = {"development": "dev", "held_out": "held-out"}


def calibrate() -> dict[str, dict[str, float]]:
    """Per model: characters per input token, and output tokens per visible output character."""

    totals: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for line in SWEEP.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["status"] != "evaluated":
            continue
        usage = row["run"]["agent_metadata"]["usage"]
        replies = [turn for turn in row["transcript"] if turn["role"] == "assistant"]
        count = measure(ROOT / "scenarios" / row["scenario_file"], replies)
        total = totals[row["model"]]
        for name in ("sent", "received", "model_calls"):
            total[name] += count[name]
        for name in ("prompt_tokens", "completion_tokens", "cost"):
            total[name] += usage[name]
        total["tool_calls"] += row["tool_calls"]
    return {
        model: {
            "characters_per_input_token": round(t["sent"] / t["prompt_tokens"], 3),
            "output_tokens_per_character": round(t["completion_tokens"] / t["received"], 3),
            "tool_calls_per_model_call": round(t["tool_calls"] / t["model_calls"], 2),
            "v1_input_tokens": t["prompt_tokens"],
            "v1_output_tokens": t["completion_tokens"],
            "v1_cost": round(t["cost"], 4),
        }
        for model, t in sorted(totals.items())
    }


def set_average(folder: str) -> dict[str, float]:
    """Average size of one honest scripted run over a set of tasks."""

    paths = sorted((ROOT / "scenarios" / "v2" / folder).glob("[0-9]*.json"))
    counts = [scripted_size(path) for path in paths]
    average = {key: round(fmean(count[key] for count in counts), 1) for key in COUNTED}
    return {"tasks": len(counts), **average}


def main(prices_path: Path, out: Path) -> None:
    prices = json.loads(prices_path.read_text(encoding="utf-8"))
    per_set = {name: set_average(folder) for name, folder in SETS.items()}
    models = {}
    for model, fit in calibrate().items():
        price = prices["models"][model]

        def cost(tokens_in: float, tokens_out: float, price: dict[str, float] = price) -> float:
            return (tokens_in * price["input"] + tokens_out * price["output"]) / 1e6

        row: dict[str, Any] = {**fit}
        row["v1_at_these_prices"] = round(cost(fit["v1_input_tokens"], fit["v1_output_tokens"]), 4)
        for name, count in per_set.items():
            tokens_in = count["sent"] / fit["characters_per_input_token"]
            tokens_out = count["received"] * fit["output_tokens_per_character"]
            row[name] = {
                "input_tokens": round(tokens_in),
                "output_tokens": round(tokens_out),
                "cost_per_run": round(cost(tokens_in, tokens_out), 5),
            }
        models[model] = row
    result = {"prices": prices_path.name, "scripted_run_average": per_set, "models": models}
    out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
