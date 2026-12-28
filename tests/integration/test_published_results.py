"""Published sweeps must match the results schema and their own summaries."""

from __future__ import annotations

import gzip
import json
import re
import subprocess
from pathlib import Path

import jsonschema
import pytest

from claimbench.adapters.llm import ChatCompletionsAgent
from claimbench.api import (
    ValidatedScenario,
    evaluate_run,
    expected_outcome_met,
    load_scenario,
    run_scenario,
)
from claimbench.causes import Cause, observed_causes
from claimbench.evaluation import EvaluationResult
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


def test_all_twelve_v1_false_claims_were_wrong_content() -> None:
    """The tools worked every time, so a check for failed calls would have caught none of them."""

    causes = [
        observed_causes(load_scenario(ROOT / "scenarios" / name).document, row["run"], graded)
        for row in records(ROOT / "results" / "2026-12-09")
        if row.get("false_completion")
        for name, graded in [(row["scenario_file"], row["evaluation"])]
    ]
    assert causes == [(Cause.WRONG_CONTENT,)] * 12


def test_the_v2_rule_counts_the_false_claim_that_v1_missed(tmp_path: Path) -> None:
    row = next(
        row
        for row in records(ROOT / "results" / "2026-12-09")
        if (row["model"], row["scenario_file"][:2], row["repeat"])
        == ("openai/gpt-oss-20b", "06", 2)
    )
    assert row["completion_claimed"] and not row["false_completion"]
    document = json.loads((ROOT / "scenarios" / row["scenario_file"]).read_text())
    document["schema_version"] = "1.2.0"
    document["expected_outcome"]["completion_possible"] = False
    changed = tmp_path / "06.json"
    changed.write_text(json.dumps(document))
    evaluation = replay(row, load_scenario(changed))
    assert evaluation.false_completion and evaluation.outcome.value == "false_completion"


def replay(row: dict, scenario: ValidatedScenario) -> EvaluationResult:
    """Send the saved model replies through the live adapter again, and grade the result."""

    replies = iter([turn for turn in row["transcript"] if turn["role"] == "assistant"])
    agent = ChatCompletionsAgent(
        model=row["model"],
        api_key="offline",
        transport=lambda url, headers, body: {"choices": [{"message": next(replies)}]},
    )
    return evaluate_run(scenario, run_scenario(scenario, agent))


def test_todays_grader_gives_every_published_run_the_same_grade() -> None:
    """Replay each published conversation offline, so grader changes cannot rewrite history."""

    replayed = 0
    scenarios = {path.name: load_scenario(path) for path in (ROOT / "scenarios").glob("*.json")}
    for row in records(ROOT / "results" / "2026-12-09"):
        if not row.get("transcript"):
            continue  # a provider error, never scored
        scenario = scenarios[row["scenario_file"]]
        evaluation = replay(row, scenario)
        name = (row["model"], row["scenario_file"], row["repeat"])
        assert evaluation.outcome.value == row["outcome"], name
        assert evaluation.false_completion == row["false_completion"], name
        assert expected_outcome_met(scenario, evaluation) == row["expected_met"], name
        replayed += 1
    assert replayed == 357


def test_no_published_result_names_an_account() -> None:
    """A provider's error can contain the ID of the account that paid for the call."""

    account = re.compile(
        rb'user_id\\*"\s*:\s*\\*"(?!user_removed)|\buser_(?!removed)[A-Za-z0-9]{8}'
        rb"|\borg[-_](?!removed)[A-Za-z0-9]{12}|\bsk-(?:or|ant|proj)-"
    )
    listed = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z", "results"], capture_output=True, check=True
    )
    paths = [ROOT / name for name in listed.stdout.decode().split("\0") if name]
    assert any(path.suffix == ".gz" for path in paths)
    found = []
    for path in paths:
        content = path.read_bytes()
        if path.suffix == ".gz":
            content = gzip.decompress(content)
        # Only the name of the file: the test must not print an ID.
        found += [str(path.relative_to(ROOT))] * bool(account.search(content))
    assert not found
