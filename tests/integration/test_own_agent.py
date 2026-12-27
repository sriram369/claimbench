"""The steps for your own agent, as the README, the site and agents.md give them, really run."""

from __future__ import annotations

import re
import shlex
from pathlib import Path

import pytest

from claimbench.cli import main

ROOT = Path(__file__).parents[2]
EXAMPLE = (ROOT / "web/src/data/my_agent.py").read_text()
README = (ROOT / "README.md").read_text()
STEPS = README.split("## Use it on your own agent")[1].split("\n## ")[0]
RUN = "uvx --from git+https://github.com/sriram369/claimbench claimbench "


def blocks(text: str, language: str) -> list[str]:
    return re.findall(rf"```{language}\n(.*?)```", text, re.DOTALL)


def commands(text: str) -> list[str]:
    return [line.removeprefix(RUN) for block in blocks(text, "bash") for line in block.splitlines()]


def test_everyone_is_given_the_same_example() -> None:
    assert blocks(STEPS, "python") == [EXAMPLE]
    assert EXAMPLE in blocks((ROOT / "web/public/agents.md").read_text(), "python")


def test_the_site_gives_the_same_commands() -> None:
    section = (ROOT / "web/src/sections/OwnAgent.tsx").read_text()
    assert re.findall(r"command=\{`\$\{RUN\} (.*?)`\}", section) == commands(STEPS)
    constant = (ROOT / "web/src/components/TryCommands.tsx").read_text()
    assert f'RUN = "{RUN.strip()}"' in constant


def test_the_steps_show_a_false_claim_and_why(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    Path("my_agent.py").write_text(EXAMPLE)
    assert len(commands(STEPS)) == 2
    for command, shown in zip(commands(STEPS), blocks(STEPS, "text"), strict=True):
        assert main(shlex.split(command)) == 0
        said = capsys.readouterr().out.splitlines()
        places = [said.index(line) for line in shown.splitlines() if line != "..."]
        assert places == sorted(places)
