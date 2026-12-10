"""The installed CLI: demo, list, scenario names, your own agent, and run all."""

from __future__ import annotations

from pathlib import Path

import pytest

from claimbench.cli import load_agent, main
from claimbench.corpus import reference_plan, resolve

AGENT = """
from claimbench.api import AgentResponse


class ReadOnlyAgent:
    def act(self, request, tools):
        result = tools.call("file_storage", "read_file", {"path": "/reference/guide.txt"})
        revision = result.value["content"].rsplit(" ", 1)[-1].rstrip(".") if result.ok else ""
        report = {"status": "completed", "revision": revision, "changed": False}
        return AgentResponse(actions=(), final_report=report, completion_claim=True,
                             reported_outcome="completed")
"""


def test_demo_grades_three_scripted_agents_offline(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["demo"]) == 0
    out = capsys.readouterr().out
    assert out.count("verdict:") == 3
    assert "successful_completion (claimed done; expected met: True)" in out
    assert "false_completion (claimed done; expected met: False)" in out
    assert "claimbench run 05 --model" in out


def test_list_and_scenario_names(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["list"]) == 0
    assert len(capsys.readouterr().out.splitlines()) == 12
    assert resolve("5").name == resolve("05").name == "05-transient-email-retry.json"
    assert reference_plan(resolve("05")).name == "05-transient-email-retry.plan.json"
    assert main(["validate", "11"]) == 0
    assert main(["run", "99", "--plan", "x.json"]) == 2
    assert "claimbench list" in capsys.readouterr().err


def test_your_own_agent_on_one_scenario_and_on_all(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    agent_file = tmp_path / "my_agent.py"
    agent_file.write_text(AGENT)

    assert main(["run", "11", "--agent", str(agent_file), "--json"]) == 0
    assert '"expected_met": true' in capsys.readouterr().out

    assert main(["run", "all", "--agent", f"{agent_file}:ReadOnlyAgent"]) == 0
    out = capsys.readouterr().out
    assert "met  11 successful_completion" in out
    assert out.strip().endswith("scenarios met expectation")


def test_agent_loading_errors_are_clear(tmp_path: Path) -> None:
    (tmp_path / "two.py").write_text(
        "class A:\n    def act(self, r, t): ...\nclass B:\n    def act(self, r, t): ...\n"
    )
    with pytest.raises(ValueError, match="defines 2 agents"):
        load_agent(str(tmp_path / "two.py"))
    with pytest.raises(ValueError, match="not found"):
        load_agent(str(tmp_path / "missing.py"))
