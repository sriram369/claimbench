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
    assert "uvx --from git+https://github.com/sriram369/claimbench claimbench start" in out


def test_list_and_scenario_names(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["list"]) == 0
    listed = capsys.readouterr().out.splitlines()
    assert len([line for line in listed if line.startswith("  ")]) == 12 + 8
    assert resolve("13").name == "13-workshop-room-emails.json"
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


def test_agent_files_with_dataclasses_and_future_annotations_load(tmp_path: Path) -> None:
    (tmp_path / "dc_agent.py").write_text(
        "from __future__ import annotations\n"
        "from dataclasses import dataclass, field\n\n"
        "@dataclass\n"
        "class DataAgent:\n"
        "    notes: list[str] = field(default_factory=list)\n\n"
        "    def act(self, request, tools):\n"
        "        raise NotImplementedError\n"
    )
    agent = load_agent(str(tmp_path / "dc_agent.py"))
    assert type(agent).__name__ == "DataAgent"


def test_run_all_honors_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    import json

    agent_file = tmp_path / "my_agent.py"
    agent_file.write_text(AGENT)
    assert main(["run", "all", "--agent", str(agent_file), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert len(payload["runs"]) == 12 and payload["met"] >= 1
    assert {"scenario_file", "outcome", "expected_met", "run", "evaluation"} <= set(
        payload["runs"][0]
    )


def test_a_saved_key_is_only_sent_to_openrouter(monkeypatch: pytest.MonkeyPatch) -> None:
    from claimbench.cli import _live_agent

    for name in ("CLAIMBENCH_API_KEY", "OPENROUTER_API_KEY", "CLAIMBENCH_BASE_URL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr("claimbench.keys.saved_key", lambda: ("saved", "the keychain"))
    assert _live_agent("m").api_key == "saved"
    monkeypatch.setenv("CLAIMBENCH_BASE_URL", "http://localhost:8080/v1")
    assert not _live_agent("m").api_key
    monkeypatch.setenv("CLAIMBENCH_API_KEY", "from the environment")
    assert _live_agent("m").api_key == "from the environment"
