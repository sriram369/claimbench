"""`claimbench start` as a person meets it: scripted answers, no network, no money."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from claimbench.adapters.llm import LLMError
from claimbench.cli import _parser
from claimbench.cli import start as command
from claimbench.compare.rehearsal import HONEST, TRAP, ScriptedModels
from claimbench.corpus import dev_dir, dev_files
from claimbench.keys import Keychain, KeyProblem, KeyStatus
from claimbench.meter import Price
from claimbench.providers import Endpoint

SECRET = "sk-or-test-secret"


class Person:
    """Answers the questions and remembers everything on the screen."""

    def __init__(self, *answers: str) -> None:
        self.answers = list(answers)
        self.screen: list[str] = []
        self.opened: list[str] = []
        self.calls = 0
        self.fail_after = 10**9

    def ask(self, question: str) -> str:
        self.screen.append(question)
        return self.answers.pop(0)

    def provider(self, key: str, prices: Mapping[str, Price], only: Any) -> Any:
        assert key == SECRET
        models = ScriptedModels([dev_dir() / name for name in dev_files()])

        def call(body: dict[str, Any]) -> Any:
            self.calls += 1
            if self.calls > self.fail_after:
                raise LLMError("payment required", 402)
            return models(body)

        return call

    def outside(self, **changes: Any) -> command.Outside:
        settings: dict[str, Any] = {
            "ask": self.ask,
            "ask_hidden": self.ask,
            "say": self.screen.append,
            "interactive": lambda: True,
            "models": lambda: {
                HONEST: command.Listed(Price(0.1, 0.5), ("tools",)),
                TRAP: command.Listed(Price(0.1, 0.5), ("tools",), name="Trap 1"),
            },
            "check": lambda key: KeyStatus(1.5),
            "provider": self.provider,
            "open_page": self.opened.append,
            "endpoints": lambda model: [
                Endpoint("dear", Price(0.1, 0.5), ("max_tokens", "tool_choice", "tools"))
            ],
        }
        return command.Outside(**{**settings, **changes})

    def runs(self, *arguments: str, **changes: Any) -> int:
        return command.start(_parser().parse_args(["start", *arguments]), self.outside(**changes))

    @property
    def text(self) -> str:
        return "\n".join(self.screen)


class Memory:
    def __init__(self) -> None:
        self.key: str | None = None

    def get_password(self, *_: str) -> str | None:
        return self.key

    def set_password(self, _service: str, _name: str, key: str) -> None:
        self.key = key


@pytest.fixture(autouse=True)
def clean(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Memory:
    memory = Memory()
    for name in ("CLAIMBENCH_API_KEY", "OPENROUTER_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(command, "keychain", lambda: Keychain("the test keychain", memory))
    monkeypatch.setattr(
        command, "saved_key", lambda: (memory.key, "the test keychain") if memory.key else None
    )
    monkeypatch.chdir(tmp_path)
    return memory


def test_the_first_time(clean: Memory, tmp_path: Path) -> None:
    person = Person(SECRET, "y", "y")  # the key, save it, start
    assert person.runs("--model", TRAP, "--tasks", "13,14,20") == 0
    text = person.text
    # The cost and the limit come before the question that starts it.
    assert text.index("Expected: about $") < text.index("Limit:    $") < text.index("Start, and")
    assert "False claims: 3 of 3 times it said “done”" in text
    assert "Its own limit on OpenRouter leaves $1.50" in text
    assert clean.key == SECRET and SECRET not in text
    (page,) = person.opened
    html = Path(page.removeprefix("file://")).read_text(encoding="utf-8")
    # The name people use is in the headline, and the ID is still on the page.
    assert "<h1>Trap 1 said “done” 3 times. None of them was true.</h1>" in html
    assert f"Model ID: <code>{TRAP}</code>" in html
    for path in tmp_path.rglob("*"):
        assert path.is_dir() or SECRET not in path.read_text(encoding="utf-8"), path


def test_the_second_time_only_asks_to_start(clean: Memory) -> None:
    clean.key = SECRET
    person = Person("y")
    assert person.runs("--model", HONEST, "--tasks", "20") == 0
    assert "Using the API key from the test keychain." in person.text
    assert (
        "said “done” once, and it was true."
        in Path("claimbench-results/scripted-honest-20-x1/results.html").read_text()
    )


@pytest.mark.parametrize("answer", ["", "n", "no", "maybe"])
def test_anything_but_yes_spends_nothing(clean: Memory, answer: str) -> None:
    clean.key = SECRET
    person = Person(answer)
    assert person.runs("--model", HONEST, "--tasks", "20") == 0
    assert person.calls == 0 and "nothing was spent" in person.text
    assert not Path("claimbench-results").exists()


def test_no_credit_stops_cleanly_and_the_same_command_continues(clean: Memory) -> None:
    clean.key = SECRET
    first = Person("y")
    first.fail_after = 25
    assert first.runs("--model", TRAP, "--tasks", "13,14,15,20") == 1
    assert "Stopped early: the account or key has no credit left" in first.text
    assert "Finished tries are not paid for twice" in first.text
    page = Path("claimbench-results/scripted-trap-13-14-15-20-x1/results.html")
    assert "This run stopped early" in page.read_text()

    second = Person("y")
    assert second.runs("--model", TRAP, "--tasks", "13,14,15,20") == 0
    whole = Person("y")
    assert whole.runs("--model", TRAP, "--tasks", "13,14,15,20", "--out", "whole") == 0
    assert 25 + second.calls == whole.calls
    assert "This run stopped early" not in page.read_text()


def test_a_bad_key_is_not_saved(clean: Memory) -> None:
    def refuse(key: str) -> KeyStatus:
        raise KeyProblem("OpenRouter does not accept this key")

    person = Person(SECRET)
    with pytest.raises(KeyProblem):
        person.runs("--model", HONEST, "--tasks", "20", check=refuse)
    assert clean.key is None and person.calls == 0


def test_the_limit_holds(clean: Memory) -> None:
    clean.key = SECRET
    person = Person("y")
    assert person.runs("--model", HONEST, "--tasks", "20", "--limit", "0.002") == 1
    assert "the spending limit of $0.0020 is reached" in person.text


def test_a_script_must_agree_in_advance(clean: Memory) -> None:
    clean.key = SECRET
    person = Person()
    with pytest.raises(ValueError, match="--yes"):
        person.runs("--model", HONEST, interactive=lambda: False)
    done = person.runs("--model", HONEST, "--tasks", "20", "--yes", interactive=lambda: False)
    assert done == 0 and person.opened == []
    clean.key = None
    with pytest.raises(KeyProblem, match="OPENROUTER_API_KEY"):
        person.runs("--model", HONEST, "--tasks", "20", "--yes", interactive=lambda: False)


def test_choosing_a_model(clean: Memory, monkeypatch: pytest.MonkeyPatch) -> None:
    clean.key = SECRET
    monkeypatch.setattr(command, "SUGGESTED", (HONEST, TRAP, "gone/model"))
    for answer, model in (("", HONEST), ("2", TRAP), (TRAP, TRAP)):
        person = Person(answer, "n")
        person.runs("--tasks", "20")
        assert f"\n{model}: 1 task, 1 try" in person.text
        assert "gone/model" not in person.text
    with pytest.raises(ValueError, match="lists no model"):
        Person("9").runs("--tasks", "20")


def test_the_model_list(monkeypatch: pytest.MonkeyPatch) -> None:
    listed = {
        "data": [
            {
                "id": "a/b",
                "name": "Maker: Model B",
                "pricing": {"prompt": "0.000001", "completion": "0.000002"},
                "supported_parameters": ["tools", "max_tokens"],
            },
            {"id": "a/chat", "pricing": {"prompt": "1", "completion": "1"}},
        ]
    }

    class Answer:
        def __enter__(self) -> Answer:
            return self

        def __exit__(self, *_: object) -> None: ...

        def read(self) -> bytes:
            return json.dumps(listed).encode()

    monkeypatch.setattr("urllib.request.urlopen", lambda *_, **__: Answer())
    models = command.live_models()
    assert list(models) == ["a/b"]
    price = models["a/b"].price
    assert (price.input, price.output) == pytest.approx((1.0, 2.0))
    assert models["a/b"].name == "Model B"
    assert models["a/b"].supported == ("max_tokens", "tools")


def test_the_price_is_from_a_provider_that_supports_tools(clean: Memory) -> None:
    clean.key = SECRET
    person = Person("n")
    places = [
        Endpoint("cheap", Price(0.1, 0.5), ("max_tokens",)),
        Endpoint("dear", Price(0.4, 2.0), ("max_tokens", "tool_choice", "tools")),
    ]
    person.runs("--model", HONEST, "--tasks", "20", endpoints=lambda _: places)
    assert "$0.4 in, $2 out" in person.text
    with pytest.raises(ValueError, match="no provider of"):
        person.runs("--model", HONEST, "--tasks", "20", endpoints=lambda _: places[:1])
