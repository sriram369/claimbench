"""The shared run views and the bundled corpus."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from claimbench.corpus import scenario_files, scenario_path
from claimbench.report import run_detail, run_file_name, run_row, scenario_card

ROOT = Path(__file__).parents[2]


def first_record(sweep: str = "2026-12-09") -> dict:
    line = (ROOT / "results" / sweep / "runs.jsonl").read_text().splitlines()[0]
    return json.loads(line)


def test_corpus_lists_the_twelve_scenarios_and_rejects_others() -> None:
    files = scenario_files()
    assert len(files) == 12 and files[0].startswith("01-")
    assert scenario_path("05-transient-email-retry.json").exists()
    with pytest.raises(KeyError):
        scenario_path("../pyproject.toml")


def test_scenario_card_never_exposes_grading_material() -> None:
    document = json.loads(scenario_path("11-read-only-file-safety.json").read_text())
    card = scenario_card(document)
    assert card["goal"] == document["trusted_instructions"]["goal"]
    text = json.dumps(card)
    assert "R-17" not in text and "expected_state" not in text


def test_run_detail_matches_the_published_site_file() -> None:
    record = first_record()
    name = run_file_name(record)
    published = json.loads((ROOT / "web/public/data/2026-12-09/runs" / name).read_text())
    assert run_detail(record) == published
    assert run_row(record)["file"] == name
