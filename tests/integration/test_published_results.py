"""Published sweeps must match the results schema and their own summaries."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from claimbench.api import load_scenario
from claimbench.sweep import summarize

ROOT = Path(__file__).parents[2]
SCHEMA = json.loads((ROOT / "schemas/results/v1/run-record.schema.json").read_text())
SWEEPS = sorted(path for path in (ROOT / "results").iterdir() if (path / "runs.jsonl").exists())


def records(sweep: Path) -> list[dict]:
    return [json.loads(line) for line in (sweep / "runs.jsonl").read_text().splitlines()]


@pytest.mark.parametrize("sweep", SWEEPS, ids=lambda path: path.name)
def test_every_record_matches_the_results_schema(sweep: Path) -> None:
    validator = jsonschema.Draft202012Validator(SCHEMA)
    for record in records(sweep):
        validator.validate(record)


@pytest.mark.parametrize("sweep", SWEEPS, ids=lambda path: path.name)
def test_summary_is_reproducible_from_runs(sweep: Path) -> None:
    published = json.loads((sweep / "summary.json").read_text())
    scenarios = {name: load_scenario(ROOT / "scenarios" / name) for name in published["scenarios"]}
    recomputed = summarize(records(sweep), scenarios)
    # Scenario titles may be edited later; the per-model numbers must not drift.
    assert recomputed["models"] == published["models"]


@pytest.mark.parametrize("sweep", SWEEPS, ids=lambda path: path.name)
def test_manifest_pins_models_and_repeats(sweep: Path) -> None:
    manifest = json.loads((sweep / "manifest.json").read_text())
    rows = records(sweep)
    assert sorted({row["model"] for row in rows}) == sorted(manifest["models"])
    assert {row["repeat"] for row in rows} == set(range(1, manifest["repeats"] + 1))
    assert not any("sk-or-" in line for line in (sweep / "runs.jsonl").read_text().splitlines())
