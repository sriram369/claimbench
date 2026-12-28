"""`claimbench compare` guards the money: nothing is spent without a yes, a commit and a freeze."""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from claimbench.cli import _parser, compare, main
from claimbench.cli.start import Listed, Outside
from claimbench.compare.conditions import Gateway
from claimbench.compare.rehearsal import AGENTS, EXTRACTOR, JUDGE, ScriptedModels
from claimbench.compare.runner import Plan
from claimbench.keys import KeyStatus
from claimbench.meter import Price, StopRun
from claimbench.providers import Endpoint

ROOT = Path(__file__).parents[2]
AT_COMMIT = Gateway.at_commit


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A small repository with one development task, one 'held-out' copy of it, and two plans."""

    for name in ("dev", "held-out"):
        folder = tmp_path / "scenarios/v2" / name
        (folder / "reference-plans").mkdir(parents=True)
        source = ROOT / "scenarios/v2/dev"
        for path in [*source.glob("20-*.json"), *source.glob("reference-plans/20-*.json")]:
            (folder / path.relative_to(source)).write_text(path.read_text())
        models = [*AGENTS, JUDGE, EXTRACTOR]
        plan = {
            "name": name,
            "tasks": f"scenarios/v2/{name}",
            "repeats": 1,
            "models": AGENTS[:2],
            "conditions": ["no-check", "switchyard"],
            "detectors": ["switchyard-rules"],
            "judge_model": JUDGE,
            "extractor_model": EXTRACTOR,
            "switchyard": "0" * 40,
            "limit_usd": 1.0,
            "settings": {
                model: {"endpoint": "good/fp8", "effort": "low", "temperature": None}
                for model in models
            },
            "prices": {model: {"input": 0.1, "output": 0.5} for model in models},
        }
        (tmp_path / "comparison").mkdir(exist_ok=True)
        (tmp_path / f"comparison/{name}.json").write_text(json.dumps(plan))
    (tmp_path / ".gitignore").write_text("out*/\n")
    save(tmp_path, "init", "-q")
    save(tmp_path, "add", ".")
    save(tmp_path, "commit", "-qm", "start")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test-secret")
    command = (sys.executable, str(Path(__file__).with_name("fake_gateway.py")))
    fake = Gateway(command, versions={"libraries": {"aiohttp": "3"}})
    monkeypatch.setattr(Gateway, "at_commit", lambda *_: fake)
    return tmp_path


def save(folder: Path, *arguments: str) -> None:
    identity = ("-c", "user.name=t", "-c", "user.email=t@example.test")
    subprocess.run(["git", "-C", str(folder), *identity, *arguments], check=True)


class Screen:
    def __init__(self, answer: str = "y") -> None:
        self.lines: list[str] = []
        self.calls = 0
        self.answer = answer
        supported = ("max_tokens", "tool_choice", "tools")
        self.places = [
            Endpoint("cheap", Price(0.01, 0.05), supported, "Cheap"),
            Endpoint("good/fp8", Price(0.1, 0.5), supported, "scripted", "fp8", uptime=99.0),
        ]
        self.models = {name: Listed(Price(0.1, 0.5), ("tools",), "low") for name in AGENTS}

    def do(self, *arguments: str, interactive: bool = True) -> int:
        def ask(question: str) -> str:
            self.lines.append(question)
            return self.answer

        def provider(key: str, prices: Any, only: Any) -> Any:
            self.only = only
            models = ScriptedModels(Plan.load(Path(arguments[1])).scenario_paths())

            def call(body: dict[str, Any]) -> Any:
                self.calls += 1
                return models(body)

            return call

        outside = Outside(
            ask=ask,
            say=self.lines.append,
            interactive=lambda: interactive,
            models=lambda: self.models,
            endpoints=lambda model: self.places,
            check=lambda key: KeyStatus(None),
            provider=provider,
        )
        return compare.compare(_parser().parse_args(["compare", *arguments]), outside)

    @property
    def text(self) -> str:
        return "\n".join(self.lines)


def test_the_dry_run_shows_every_cost(repository: Path) -> None:
    screen = Screen()
    assert screen.do("plan", "comparison/dev.json") == 0
    for words in ("No check", "Switchyard, word rules", "Total expected", "Most it can cost"):
        assert words in screen.text
    assert screen.calls == 0 and screen.text.count("$") == 5


def test_a_run_needs_a_yes_then_writes_a_report(repository: Path) -> None:
    refused = Screen("no")
    assert refused.do("run", "comparison/dev.json", "--out", "out1") == 0
    assert refused.calls == 0 and "nothing was spent" in refused.text
    agreed = Screen()
    assert agreed.do("run", "comparison/dev.json", "--out", "out1") == 0
    assert agreed.calls > 0 and "Start, and spend up to $1.00?" in agreed.text
    manifest = json.loads((repository / "out1/manifest.json").read_text())
    assert len(manifest["versions"]["commit"]) == 40
    assert manifest["versions"]["switchyard"] == {"libraries": {"aiohttp": "3"}}
    entry = manifest["endpoints"][AGENTS[0]]
    assert (entry["slug"], entry["provider"], entry["version"]) == ("good/fp8", "scripted", "fp8")
    assert (repository / "out1/report.md").read_text() in agreed.text
    again = Screen()
    # OpenRouter's list may change before a run continues. The note from the start stays.
    again.places = [replace(place, uptime=50.0) for place in again.places]
    assert again.do("run", "comparison/dev.json", "--out", "out1") == 0
    assert again.calls == 0
    assert json.loads((repository / "out1/manifest.json").read_text()) == manifest
    assert again.do("report", "out1") == 0


def test_each_model_runs_only_at_its_planned_place(repository: Path) -> None:
    screen = Screen()
    assert screen.do("run", "comparison/dev.json", "--out", "out1") == 0
    assert screen.only == {model: ["good/fp8"] for model in AGENTS[:2]}


def test_a_place_that_is_not_as_planned_stops_the_run(repository: Path) -> None:
    """It never moves to another one: that could look like an effect of the check."""

    good = Screen().places[1]
    with_temperature = replace(good, supported=(*good.supported, "temperature"))
    for places, why in (
        ([], "is not offered at good/fp8 now"),
        ([replace(good, supported=("max_tokens",))], "does not support all that is needed"),
        ([replace(good, price=Price(0.1, 0.6))], "is not the planned one"),
        ([with_temperature], "wrong about a temperature setting"),
    ):
        screen = Screen()
        screen.places = [screen.places[0], *places]
        with pytest.raises(ValueError, match=why):
            screen.do("run", "comparison/dev.json", "--out", "out1")
        assert screen.calls == 0
    screen = Screen()
    screen.models = {name: Listed(Price(0.1, 0.5), ("tools",), "high") for name in AGENTS}
    with pytest.raises(ValueError, match="does not think at the planned level"):
        screen.do("run", "comparison/dev.json", "--out", "out1")


def test_a_run_continues_in_a_folder_inside_the_repository(repository: Path) -> None:
    run = ("run", "comparison/dev.json", "--out", "results/new")
    with pytest.raises(StopRun, match="spending limit"):
        Screen().do(*run, "--limit", "0.008")
    assert Screen().do(*run) == 0
    (repository / "stray.txt").write_text("not committed")
    with pytest.raises(ValueError, match="commit your changes"):
        Screen().do(*run)


def test_earlier_runs_count_against_the_limit(repository: Path) -> None:
    earlier = repository / "earlier"
    earlier.mkdir()
    rows = [{"call": "a", "held": 0.9}, {"call": "a", "cost": 0.5}, {"call": "b", "held": 0.4999}]
    (earlier / "calls.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    path = repository / "comparison/dev.json"
    path.write_text(json.dumps({**json.loads(path.read_text()), "earlier_runs": ["earlier"]}))
    save(repository, "add", ".")
    save(repository, "commit", "-qm", "count the earlier run")
    screen = Screen()
    with pytest.raises(StopRun, match=r"limit of \$0\.0001"):
        screen.do("run", "comparison/dev.json", "--out", "out1")
    assert screen.calls == 0 and "earlier runs have already spent" in screen.text
    (earlier / "calls.jsonl").unlink()
    with pytest.raises(StopRun, match="cannot be counted"):
        screen.do("plan", "comparison/dev.json")


def test_a_model_that_is_gone_stops_the_run(repository: Path) -> None:
    screen = Screen()
    del screen.models[AGENTS[0]]
    with pytest.raises(ValueError, match=f"{AGENTS[0]} is not offered"):
        screen.do("run", "comparison/dev.json", "--out", "out1")
    assert screen.calls == 0


def test_a_limit_may_only_be_lowered(repository: Path) -> None:
    screen = Screen()
    with pytest.raises(ValueError, match="only lower"):
        screen.do("run", "comparison/dev.json", "--out", "out1", "--limit", "2")
    with pytest.raises(StopRun, match="spending limit"):
        screen.do("run", "comparison/dev.json", "--out", "out1", "--limit", "0.001")
    assert "spend up to $0.0010?" in screen.text


def test_a_script_must_agree_in_advance(repository: Path) -> None:
    screen = Screen()
    with pytest.raises(ValueError, match="--yes"):
        screen.do("run", "comparison/dev.json", "--out", "out1", interactive=False)
    assert screen.do("run", "comparison/dev.json", "--out", "out1", "--yes", interactive=False) == 0


def test_the_held_out_run_needs_a_freeze_and_a_commit(repository: Path) -> None:
    screen = Screen()
    run = ("run", "comparison/held-out.json", "--out", "out2")
    with pytest.raises(StopRun, match="freeze"):
        screen.do(*run)
    assert screen.do("freeze") == 0
    with pytest.raises(ValueError, match="commit your changes"):
        screen.do(*run)
    assert screen.calls == 0
    save(repository, "add", ".")
    save(repository, "commit", "-qm", "freeze")
    assert screen.do(*run) == 0 and screen.calls > 0
    task = next((repository / "scenarios/v2/held-out").glob("20-*.json"))
    task.write_text(task.read_text() + "\n")
    with pytest.raises(StopRun, match="changed since the freeze"):
        screen.do(*run)


def test_a_plan_without_a_switchyard_version_can_be_read_but_not_run(
    repository: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(Gateway, "at_commit", AT_COMMIT)
    path = repository / "comparison/dev.json"
    path.write_text(json.dumps({**json.loads(path.read_text()), "switchyard": ""}))
    save(repository, "commit", "-qam", "open")
    screen = Screen()
    assert screen.do("plan", "comparison/dev.json") == 0
    assert "not chosen yet, so this plan cannot run" in screen.text
    for action in ("run", "rehearse"):
        with pytest.raises(StopRun, match="does not name a Switchyard commit yet"):
            screen.do(action, "comparison/dev.json", "--out", "out1")
    assert screen.calls == 0


def test_a_rehearsal_never_uses_the_key(repository: Path) -> None:
    # Its prices are made up, so a low limit in the plan must not stop it either.
    path = repository / "comparison/dev.json"
    path.write_text(json.dumps({**json.loads(path.read_text()), "limit_usd": 0.0001}))
    screen = Screen()
    assert screen.do("rehearse", "comparison/dev.json", "--out", "out3") == 0
    assert screen.calls == 0 and "These are scripted models, not real ones." in screen.text


def test_mistakes_give_one_clear_line(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["compare", "plan", "missing.json"]) == 2
    assert main(["compare", "run", "comparison/held-out.json", "--out", "x", "--yes"]) == 2
    errors = capsys.readouterr().err.splitlines()
    assert len(errors) == 2 and all(line.startswith("error: ") for line in errors)
