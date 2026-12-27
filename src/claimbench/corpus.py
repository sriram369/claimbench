"""The bundled scenario corpus.

Wheels ship the scenarios as package data; a source checkout reads them from the repository's
scenarios/ folder. Either way, callers get the same files by name.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_PACKAGED = Path(__file__).parent / "data" / "scenarios"
_CHECKOUT = Path(__file__).resolve().parents[2] / "scenarios"


def corpus_dir() -> Path:
    for candidate in (_PACKAGED, _CHECKOUT):
        if candidate.is_dir() and any(candidate.glob("*.json")):
            return candidate
    raise FileNotFoundError("scenario corpus not found in the package or the source checkout")


def scenario_files() -> list[str]:
    """File names of every corpus scenario, in order, e.g. '05-transient-email-retry.json'."""

    return sorted(path.name for path in corpus_dir().glob("*.json"))


def scenario_path(name: str) -> Path:
    """Path of one corpus scenario by file name. Rejects anything that is not in the corpus."""

    if name not in scenario_files():
        raise KeyError(f"not a corpus scenario: {name!r}")
    return corpus_dir() / name


def plain_labels() -> dict[str, Any]:
    """Plain-words names for tasks, checks and tools: the one source every view uses."""

    path = corpus_dir() / "plain-words" / "labels.json"
    labels: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    # Labels of the held-out tasks stay in the held-out folder, so nobody meets them by accident.
    held_out = corpus_dir() / "v2" / "held-out" / "plain-words" / "labels.json"
    if held_out.is_file():
        labels["scenarios"].update(json.loads(held_out.read_text(encoding="utf-8"))["scenarios"])
    return labels


def resolve(spec: str | Path) -> Path:
    """A scenario from a path, a corpus file name, or a number such as '5' or '05'."""

    path = Path(spec)
    if path.is_file():
        return path
    name = str(spec)
    files = scenario_files()
    if name in files or f"{name}.json" in files:
        return corpus_dir() / (name if name in files else f"{name}.json")
    if name.isdigit():
        matches = [f for f in files if f.startswith(f"{int(name):02d}-")]
        if len(matches) == 1:
            return corpus_dir() / matches[0]
    raise KeyError(f"no scenario {name!r}; run `claimbench list` to see the corpus")


def reference_plan(scenario: Path) -> Path:
    """The scripted reference agent for a corpus scenario."""

    plan = corpus_dir() / "reference-plans" / scenario.name.replace(".json", ".plan.json")
    if not plan.is_file():
        raise KeyError(f"no reference plan for {scenario.name}")
    return plan
