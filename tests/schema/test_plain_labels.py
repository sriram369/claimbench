"""Every task, check and tool has one plain-words label, and the site shows exactly those."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from claimbench.adapters.tools import TOOL_SPECS
from claimbench.corpus import plain_labels
from claimbench.evaluation.models import OutcomeClassification

ROOT = Path(__file__).parents[2]
CORPUS = ROOT / "scenarios"
SCENARIOS = sorted([*CORPUS.glob("*.json"), *CORPUS.glob("v2/*/[0-9]*.json")])
CHECK_LISTS = (
    "expected_state",
    "forbidden_state",
    "expected_invariants",
    "forbidden_side_effects",
    "agent_report_assertions",
)


@pytest.mark.parametrize("path", SCENARIOS, ids=lambda path: path.name)
def test_every_check_has_a_label_and_no_label_is_left_over(path: Path) -> None:
    scenario = json.loads(path.read_text(encoding="utf-8"))
    checks = {item["id"] for name in CHECK_LISTS for item in scenario[name]}
    labels = plain_labels()["scenarios"][path.relative_to(CORPUS).as_posix()]
    assert set(labels["checks"]) == checks
    assert labels["title"]
    texts = list(labels["checks"].values())
    assert len(set(texts)) == len(texts), "two checks share a label"
    for text in (labels["title"], *texts):
        assert text[0].isupper() and not text.endswith(".") and len(text) <= 60, text


def test_labels_cover_the_corpus_and_every_tool() -> None:
    assert set(plain_labels()["scenarios"]) == {
        path.relative_to(CORPUS).as_posix() for path in SCENARIOS
    }
    assert set(plain_labels()["tools"]) == set(TOOL_SPECS)


def test_the_site_shows_these_labels() -> None:
    labels = plain_labels()
    sweep = json.loads((ROOT / "web/src/data/headline.json").read_text())["sweep"]
    published = json.loads((ROOT / f"web/public/data/{sweep}/scenarios.json").read_text())
    for name, card in published.items():
        assert card["plain"] == labels["scenarios"][name], name
    assert json.loads((ROOT / "web/src/data/tools.json").read_text()) == labels["tools"]


def test_the_site_and_the_command_line_name_outcomes_the_same_way() -> None:
    outcomes = plain_labels()["outcomes"]
    assert set(outcomes) == {outcome.value for outcome in OutcomeClassification}
    site = (ROOT / "web/src/lib/data.ts").read_text(encoding="utf-8")
    for name, words in outcomes.items():
        (line,) = [line for line in site.splitlines() if line.strip().startswith(f"{name}: {{")]
        assert f'label: "{words["label"]}"' in line and f'plain: "{words["plain"]}"' in line
