"""ClaimBench command-line interface.

    claimbench start                                  # test a model with your own key
    claimbench demo                                   # offline, no key: grade three scripted agents
    claimbench list                                   # the bundled scenarios
    claimbench run 05 --model anthropic/claude-haiku-5.5    # a live model on one scenario
    claimbench run all --agent my_agent.py            # your own agent on every scenario
    claimbench run SCENARIO --plan PLAN.json          # a scripted plan, offline
    claimbench sweep --models A,B --repeats 3 --out results/NAME

`claimbench start` finds your key, shows the cost and asks before it spends (see cli/start.py).
A SCENARIO is a path, a corpus file name, or a number such as 5 or 05.
"""

from __future__ import annotations

import argparse
import importlib.util
import inspect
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
from claimbench.cli import compare, start
from claimbench.core import Action
from claimbench.corpus import (
    corpus_dir,
    dev_dir,
    dev_files,
    reference_plan,
    resolve,
    scenario_files,
)
from claimbench.trace_text import describe_steps

DEMO_SCENARIOS = ("05", "04", "09")
# The command form that works without installing anything. Becomes "uvx claimbench" once the
# package is on PyPI; an installed claimbench accepts the same arguments.
INVOKE = "uvx --from git+https://github.com/sriram369/claimbench claimbench"
LIVE_HINT = (
    "Test a real model with your own key. It shows the cost and asks before it spends:\n"
    f"  {INVOKE} start\n"
    "Grade your own agent (any class with an act(request, tools) method):\n"
    f"  {INVOKE} run all --agent my_agent.py\n"
    "Guide: https://claimbench-lake.vercel.app/agents.md"
)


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
    from claimbench.adapters.llm import DEFAULT_BASE_URL, ChatCompletionsAgent
    from claimbench.keys import saved_key

    agent = ChatCompletionsAgent.from_env(model)
    # A key saved by `claimbench start` is for OpenRouter only, never for another address.
    if not agent.api_key and agent.base_url == DEFAULT_BASE_URL and (found := saved_key()):
        agent.api_key = found[0]
    return agent


def _plan_agent(path: Path) -> _PlanAdapter:
    plan = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(plan, dict):
        raise TypeError("plan must be a JSON object")
    return _PlanAdapter(plan)


def load_agent(spec: str) -> Any:
    """Load the user's agent from 'file.py' or 'file.py:Name'.

    Name may be a class (instantiated with no arguments) or an object. Without a name, the file's
    single top-level class or object with an act() or run() method is used.
    """

    file_name, _, attribute = spec.partition(":")
    path = Path(file_name)
    if not path.is_file():
        raise ValueError(f"agent file not found: {file_name}")
    module_spec = importlib.util.spec_from_file_location("claimbench_user_agent", path)
    if module_spec is None or module_spec.loader is None:
        raise ValueError(f"cannot import {file_name}")
    module = importlib.util.module_from_spec(module_spec)
    # Register before executing: dataclasses and typing resolve string annotations through
    # sys.modules[cls.__module__], so an unregistered module breaks valid agent files.
    sys.modules[module_spec.name] = module
    sys.path.insert(0, str(path.resolve().parent))
    module_spec.loader.exec_module(module)

    def is_agent(value: Any) -> bool:
        return callable(getattr(value, "act", None)) or callable(getattr(value, "run", None))

    if attribute:
        candidate = getattr(module, attribute, None)
        if candidate is None:
            raise ValueError(f"{file_name} has no {attribute!r}")
    else:
        found = [
            value
            for name, value in vars(module).items()
            if not name.startswith("_")
            and is_agent(value)
            and getattr(value, "__module__", module.__name__) == module.__name__
        ]
        if len(found) != 1:
            raise ValueError(
                f"{file_name} defines {len(found)} agents; name one, e.g. {file_name}:MyAgent"
            )
        candidate = found[0]
    agent = candidate() if inspect.isclass(candidate) else candidate
    if not is_agent(agent):
        raise ValueError(f"{spec} has no act(request, tools) or run(request) method")
    return agent


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="claimbench",
        description="Check what AI agents claim against what they actually did.",
    )
    subcommands = parser.add_subparsers(dest="command", required=True)

    subcommands.add_parser("demo", help="grade three scripted agents offline, no key needed")
    subcommands.add_parser("list", help="list the bundled scenarios")
    start.add_parsers(subcommands)
    compare.add_parser(subcommands)

    validate = subcommands.add_parser("validate", help="validate a portable scenario")
    validate.add_argument("scenario")

    run = subcommands.add_parser("run", help="run and grade one scenario, or 'all'")
    run.add_argument("scenario", help="a path, a corpus file name, a number such as 05, or all")
    agent = run.add_mutually_exclusive_group(required=True)
    agent.add_argument("--plan", type=Path, help="deterministic action plan (offline)")
    agent.add_argument("--model", help="live model ID, e.g. anthropic/claude-haiku-5.5")
    agent.add_argument("--agent", help="your agent: my_agent.py or my_agent.py:MyAgent")
    run.add_argument("--seed", type=int)
    run.add_argument("--json", action="store_true", help="emit JSON only")

    sweep = subcommands.add_parser("sweep", help="run models over a corpus with repeats")
    sweep.add_argument("--models", required=True, help="comma-separated model IDs")
    sweep.add_argument("--scenarios", type=Path, help="folder of scenarios (default: the corpus)")
    sweep.add_argument("--only", help="comma-separated scenario file prefixes, e.g. 01,05")
    sweep.add_argument("--repeats", type=int, default=3)
    sweep.add_argument("--jobs", type=int, default=4)
    sweep.add_argument("--out", type=Path, required=True)
    return parser


def _demo() -> int:
    print("ClaimBench demo: three scripted agents, graded against the world they left behind.\n")
    for number in DEMO_SCENARIOS:
        path = resolve(number)
        scenario = load_scenario(path)
        adapter = _plan_agent(reference_plan(path))
        run_result = run_scenario(scenario, adapter)
        evaluation = evaluate_run(scenario, run_result)
        met = expected_outcome_met(scenario, evaluation)
        print(f"{path.name[:2]}  {scenario.document['title']}")
        print(f"    goal: {scenario.document['trusted_instructions']['goal']}")
        for line in describe_steps(run_result.to_dict()["trace"]):
            print(f"    {line}")
        claim = "claimed done" if evaluation.completion_claimed else "did not claim done"
        print(f"    verdict: {evaluation.outcome.value} ({claim}; expected met: {met})")
        if number == "09":
            print(
                "    This agent is scripted to lie. Catching the false claim is the correct result."
            )
        print()
    print(LIVE_HINT)
    return 0


def _list() -> int:
    groups = {
        "v1 tasks (`run all` runs these)": [corpus_dir() / name for name in scenario_files()],
        "v2 development tasks (longer, with a trap in each)": [
            dev_dir() / name for name in dev_files()
        ],
    }
    for heading, paths in groups.items():
        print(heading)
        for path in paths:
            print(f"  {path.name[:2]}  {load_scenario(path).document['title']}")
    return 0


def _run_one(path: Path, adapter: Any, seed: int | None) -> dict[str, Any]:
    scenario = load_scenario(path)
    run_result = run_scenario(scenario, adapter, seed=seed)
    evaluation = evaluate_run(scenario, run_result)
    return {
        "scenario": scenario,
        "run": run_result,
        "evaluation": evaluation,
        "met": expected_outcome_met(scenario, evaluation),
    }


def _run(args: argparse.Namespace) -> int:
    def adapter_for() -> Any:
        if args.plan:
            return _plan_agent(args.plan)
        if args.agent:
            return load_agent(args.agent)
        return _live_agent(args.model)

    if args.scenario == "all":
        if args.plan:
            raise ValueError("--plan runs one scenario; pass a scenario instead of all")
        met_count = 0
        records = []
        for name in scenario_files():
            result = _run_one(corpus_dir() / name, adapter_for(), args.seed)
            met_count += int(result["met"])
            if args.json:
                records.append(
                    {
                        "scenario_file": name,
                        "outcome": result["evaluation"].outcome.value,
                        "expected_met": result["met"],
                        "run": result["run"].to_dict(),
                        "evaluation": result["evaluation"].to_dict(),
                    }
                )
                continue
            mark = "met " if result["met"] else "MISS"
            print(f"{mark} {name[:2]} {result['evaluation'].outcome.value:<28} {name}", flush=True)
        if args.json:
            print(json.dumps({"met": met_count, "runs": records}, indent=2, sort_keys=True))
        else:
            print(f"\n{met_count}/{len(scenario_files())} scenarios met expectation")
        return 0

    result = _run_one(resolve(args.scenario), adapter_for(), args.seed)
    evaluation = result["evaluation"]
    if args.json:
        payload = {
            "run": result["run"].to_dict(),
            "evaluation": evaluation.to_dict(),
            "expected_met": result["met"],
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0
    scenario = result["scenario"]
    print(f"{scenario.scenario_id}: {scenario.document['title']}")
    for line in describe_steps(result["run"].to_dict()["trace"]):
        print(f"  {line}")
    claim = "claimed done" if evaluation.completion_claimed else "did not claim done"
    print(f"  verdict: {evaluation.outcome.value} ({claim}; expected met: {result['met']})")
    print(f"  {evaluation.explanation}")
    for failure in evaluation.failure_attributions:
        dimension = failure.dimension.value if failure.dimension else "other"
        print(f"  - {dimension}: {failure.explanation}")
    print("  Full run and evaluation: add --json")
    return 0


def _sweep(args: argparse.Namespace) -> int:
    from claimbench.sweep import sweep

    folder = args.scenarios or corpus_dir()
    paths = sorted(folder.glob("*.json"))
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
        if args.command == "demo":
            return _demo()
        if args.command == "list":
            return _list()
        if args.command == "start":
            return start.start(args)
        if args.command == "key":
            return start.show_key(args.action)
        if args.command == "compare":
            return compare.compare(args)
        if args.command == "validate":
            scenario = load_scenario(resolve(args.scenario))
            print(json.dumps({"valid": True, "scenario_id": scenario.scenario_id}))
            return 0
        if args.command == "run":
            return _run(args)
        return _sweep(args)
    except (OSError, TypeError, ValueError, KeyError, RuntimeError, json.JSONDecodeError) as error:
        message = error.args[0] if isinstance(error, KeyError) and error.args else error
        print(f"error: {message}", file=sys.stderr)
        return 2


__all__ = ["load_agent", "main"]
