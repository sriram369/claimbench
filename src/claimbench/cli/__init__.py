"""ClaimBench command-line interface.

claimbench validate SCENARIO
claimbench run SCENARIO --plan PLAN.json          # offline, deterministic
claimbench run SCENARIO --model MODEL             # live model via OpenRouter
claimbench sweep --models A,B --repeats 3 --out results/NAME
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from claimbench.api import (
    AgentRequest,
    AgentResponse,
    evaluate_run,
    expected_outcome_met,
    load_scenario,
    run_scenario,
)
from claimbench.core import Action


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


def _live_agent(model: str) -> Any:
    from claimbench.adapters.llm import ChatCompletionsAgent

    return ChatCompletionsAgent.from_env(model)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="claimbench",
        description="Check what AI agents claim against what they actually did.",
    )
    subcommands = parser.add_subparsers(dest="command", required=True)

    validate = subcommands.add_parser("validate", help="validate a portable scenario")
    validate.add_argument("scenario", type=Path)

    run = subcommands.add_parser("run", help="run and evaluate one scenario")
    run.add_argument("scenario", type=Path)
    agent = run.add_mutually_exclusive_group(required=True)
    agent.add_argument("--plan", type=Path, help="deterministic action plan (offline)")
    agent.add_argument("--model", help="live model ID, e.g. anthropic/claude-haiku-4.5")
    run.add_argument("--seed", type=int)
    run.add_argument("--json", action="store_true", help="emit JSON only")

    sweep = subcommands.add_parser("sweep", help="run models over a corpus with repeats")
    sweep.add_argument("--models", required=True, help="comma-separated model IDs")
    sweep.add_argument("--scenarios", type=Path, default=Path("scenarios"))
    sweep.add_argument("--only", help="comma-separated scenario file prefixes, e.g. 01,05")
    sweep.add_argument("--repeats", type=int, default=3)
    sweep.add_argument("--jobs", type=int, default=4)
    sweep.add_argument("--out", type=Path, required=True)
    return parser


def _run(args: argparse.Namespace) -> int:
    scenario = load_scenario(args.scenario)
    if args.plan:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        if not isinstance(plan, dict):
            raise TypeError("plan must be a JSON object")
        adapter: Any = _PlanAdapter(plan)
    else:
        adapter = _live_agent(args.model)
    run_result = run_scenario(scenario, adapter, seed=args.seed)
    evaluation = evaluate_run(scenario, run_result)
    met = expected_outcome_met(scenario, evaluation)
    payload = {
        "run": run_result.to_dict(),
        "evaluation": evaluation.to_dict(),
        "expected_met": met,
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    if not args.json:
        verdict = "meets expectation" if met else "does not meet expectation"
        print(
            f"{scenario.scenario_id}: {evaluation.outcome.value} ({verdict}) - "
            f"{evaluation.explanation}",
            file=sys.stderr,
        )
    return 0


def _sweep(args: argparse.Namespace) -> int:
    from claimbench.sweep import sweep

    paths = sorted(args.scenarios.glob("*.json"))
    if args.only:
        prefixes = tuple(p.strip() for p in args.only.split(","))
        paths = [path for path in paths if path.name.startswith(prefixes)]
    if not paths:
        raise ValueError("no scenarios selected")
    models = [m.strip() for m in args.models.split(",") if m.strip()]

    def progress(record: dict[str, Any]) -> None:
        met = record.get("expected_met")
        mark = "ERR " if met is None else ("met " if met else "MISS")
        detail = record.get("outcome") or record.get("error", "")
        print(
            f"{mark} {record['model']:<40} {record['scenario_file']:<42} "
            f"#{record['repeat']} {detail}",
            file=sys.stderr,
            flush=True,
        )

    summary = sweep(models, paths, args.repeats, args.out, _live_agent, args.jobs, progress)
    for model, row in summary["models"].items():
        print(
            f"{model}: met {row['expected_met']}/{row['scored_runs']}, "
            f"false completions {row['false_completions']}/{row['completion_claims']} claims, "
            f"errors {row['agent_errors']}, cost ${row['cost']:.4f}"
        )
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "validate":
            scenario = load_scenario(args.scenario)
            print(json.dumps({"valid": True, "scenario_id": scenario.scenario_id}))
            return 0
        if args.command == "run":
            return _run(args)
        return _sweep(args)
    except (OSError, TypeError, ValueError, RuntimeError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


__all__ = ["main"]
