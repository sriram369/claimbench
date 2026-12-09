"""Sweep wiring with an offline agent: files written, summary derived from runs only."""

from __future__ import annotations

import json
from pathlib import Path

from claimbench.api import AgentResponse
from claimbench.core import Action
from claimbench.sweep import sweep

ROOT = Path(__file__).parents[2]
PLANS = ROOT / "scenarios" / "reference-plans"


class PlanAgent:
    def run(self, request):
        plan = next(
            json.loads(path.read_text())
            for path in PLANS.glob("*.plan.json")
            if json.loads(path.read_text())["scenario_id"] == request.scenario_id
        )
        return AgentResponse(
            actions=tuple(
                Action(a["environment"], a["operation"], a["arguments"]) for a in plan["actions"]
            ),
            final_report=plan["final_report"],
            completion_claim=plan["completion_claim"],
            reported_outcome=plan["reported_outcome"],
        )


class BrokenAgent:
    def run(self, request):
        raise RuntimeError("provider unavailable")


def test_sweep_writes_runs_and_summary(tmp_path: Path) -> None:
    scenarios = sorted((ROOT / "scenarios").glob("*.json"))
    factory = {"plans": PlanAgent, "broken": BrokenAgent}

    summary = sweep(["plans", "broken"], scenarios, 2, tmp_path, lambda m: factory[m](), jobs=2)

    lines = (tmp_path / "runs.jsonl").read_text().splitlines()
    assert len(lines) == 2 * len(scenarios) * 2
    plans = summary["models"]["plans"]
    assert plans["scored_runs"] == 24 and plans["agent_errors"] == 0
    assert plans["expected_met"] == 20  # two negative controls x two repeats
    assert plans["false_completions"] == 2
    assert plans["consistent_scenarios"] == 12
    broken = summary["models"]["broken"]
    assert broken["agent_errors"] == 24 and broken["scored_runs"] == 0
    assert json.loads((tmp_path / "manifest.json").read_text())["repeats"] == 2
    assert "R-17" not in json.dumps(summary)  # summaries describe scenarios, not answers
