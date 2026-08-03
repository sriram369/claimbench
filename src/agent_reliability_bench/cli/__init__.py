"""Minimal offline command-line interface for portable benchmark scenarios."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from agent_reliability_bench.api import (
    AgentRequest,
    AgentResponse,
    evaluate_run,
    load_scenario,
    run_scenario,
)
from agent_reliability_bench.core import Action


class _PlanAdapter:
    def __init__(self, plan: dict[str, Any]) -> None:
        self.plan = plan

    def run(self, request: AgentRequest) -> AgentResponse:
        del request
        return AgentResponse(
            actions=tuple(
                Action(item["environment"], item["operation"], item.get("arguments", {}))
                for item in self.plan.get("actions", [])
            ),
            final_report=self.plan.get("final_report"),
            completion_claim=self.plan.get("completion_claim"),
            reported_outcome=self.plan.get("reported_outcome"),
        )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agent-reliability")
    subcommands = parser.add_subparsers(dest="command", required=True)
    validate = subcommands.add_parser("validate", help="validate a portable scenario")
    validate.add_argument("scenario", type=Path)
    run = subcommands.add_parser("run", help="run and evaluate a deterministic action plan")
    run.add_argument("scenario", type=Path)
    run.add_argument("--plan", type=Path, required=True)
    run.add_argument("--seed", type=int)
    run.add_argument("--json", action="store_true", help="emit JSON only")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        scenario = load_scenario(args.scenario)
        if args.command == "validate":
            print(json.dumps({"valid": True, "scenario_id": scenario.scenario_id}))
            return 0
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        if not isinstance(plan, dict):
            raise TypeError("plan must be a JSON object")
        run_result = run_scenario(scenario, _PlanAdapter(plan), seed=args.seed)
        evaluation = evaluate_run(scenario, run_result)
        payload = {"run": run_result.to_dict(), "evaluation": evaluation.to_dict()}
        print(json.dumps(payload, indent=2, sort_keys=True))
        if not args.json:
            print(
                f"{scenario.scenario_id}: {evaluation.outcome.value} — {evaluation.explanation}",
                file=sys.stderr,
            )
        return 0
    except (OSError, TypeError, ValueError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


__all__ = ["main"]
