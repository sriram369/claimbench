"""`claimbench compare`: run a comparison plan. For people who work on ClaimBench itself.

    claimbench compare plan comparison/pilot.json                 the plan and its cost; free
    claimbench compare rehearse comparison/pilot.json --out DIR   scripted models; free
    claimbench compare run comparison/pilot.json --out DIR        real models; costs money
    claimbench compare report DIR                                 the results in words
    claimbench compare freeze                                     lock everything before the end run

Run it from the top folder of the repository. It needs uv, and a copy of Switchyard next to it.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Callable
from dataclasses import replace
from importlib.metadata import version
from pathlib import Path

from claimbench.cli.start import Outside, get_key
from claimbench.compare.analysis import analyse, report
from claimbench.compare.conditions import CONDITIONS, Gateway
from claimbench.compare.rehearsal import AGENTS, EXTRACTOR, JUDGE, ScriptedModels
from claimbench.compare.runner import (
    DETECTORS,
    Plan,
    check_frozen,
    commit_of,
    expected_costs,
    freeze,
    run_comparison,
    spent_before,
)
from claimbench.meter import Price, dollars
from claimbench.providers import Endpoint, usable


def add_parser(subcommands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    compare = subcommands.add_parser("compare", help="compare ways to stop false claims")
    actions = compare.add_subparsers(dest="action", required=True)
    for name, about in (
        ("plan", "show a plan and what it would cost; free"),
        ("rehearse", "run a plan with scripted models; free"),
        ("run", "run a plan with real models; costs money"),
    ):
        action = actions.add_parser(name, help=about)
        action.add_argument("plan", type=Path)
        if name == "plan":
            continue
        action.add_argument("--out", type=Path, required=True, help="folder for the results")
        action.add_argument("--switchyard", type=Path, default=Path("../switchyard"))
        if name == "run":
            action.add_argument("--limit", type=float, help="spend less than the plan allows")
            action.add_argument("--yes", action="store_true", help="do not ask before spending")
    action = actions.add_parser("report", help="show the results of a finished run")
    action.add_argument("out", type=Path)
    actions.add_parser("freeze", help="lock tasks, code, plans and analysis before the end run")


def compare(args: argparse.Namespace, outside: Outside | None = None) -> int:
    outside = outside or Outside()
    say = outside.say
    if args.action == "freeze":
        say(f"Wrote {freeze(Path.cwd())}. Commit it before the held-out run.")
        return 0
    if args.action == "report":
        _write_report(args.out, say)
        return 0
    plan = Plan.load(args.plan)
    if args.action == "rehearse":
        plan = rehearsal_of(plan)
        gateway = Gateway.at_commit(args.switchyard, plan.switchyard, args.out / "gw")
        run_comparison(plan, args.out, ScriptedModels(plan.scenario_paths()), gateway, say=say)
        _write_report(args.out, say)
        return 0
    say(describe(plan))
    if args.action == "plan":
        return 0
    if args.limit is not None:
        if args.limit > plan.limit_usd:
            raise ValueError("--limit may only lower the plan's own limit")
        plan = replace(plan, limit_usd=args.limit)
    check_frozen(plan, Path.cwd())
    commit = commit_of(Path.cwd(), besides=args.out)
    if "changes" in commit:
        raise ValueError("commit your changes first, so that the results name an exact version")
    if not args.yes and not outside.interactive():
        raise ValueError("this command asks before it spends. In a script, add --yes")
    endpoints = _check_settings(plan, outside)
    gateway = Gateway.at_commit(args.switchyard, plan.switchyard, args.out / "gw")
    key = get_key(outside)
    if not args.yes:
        answer = outside.ask(f"Start, and spend up to {dollars(plan.limit_usd)}? [y/N] ")
        if answer.strip().lower() not in ("y", "yes"):
            say("Nothing was run and nothing was spent.")
            return 0
    versions = {"claimbench": version("claimbench"), "commit": commit}
    upstream = outside.provider(key, plan.prices, {m: [e.slug] for m, e in endpoints.items()})
    run_comparison(
        plan, args.out, upstream, gateway, versions=versions, endpoints=endpoints, say=say
    )
    _write_report(args.out, say)
    return 0


def _check_settings(plan: Plan, outside: Outside) -> dict[str, Endpoint]:
    """The live entry of each planned endpoint. Refuses to start if it is not as planned.

    Then wait, or change the plan. Never use another endpoint: it can run another version of the
    model, and that could look like an effect of the check.
    """

    listed = outside.models()
    found, problems = {}, []
    for model in plan.used_models():
        planned = plan.settings[model]
        entry = next((e for e in outside.endpoints(model) if e.slug == planned.endpoint), None)
        if model not in listed or entry is None:
            problems.append(f"{model} is not offered at {planned.endpoint} now")
            continue
        found[model] = entry
        if entry not in usable([entry]):
            problems.append(f"{entry.slug} does not support all that is needed for {model}")
        if entry.price != plan.prices[model]:
            problems.append(f"the price of {model} at {entry.slug} is not the planned one")
        if (planned.temperature is not None) != ("temperature" in entry.supported):
            problems.append(f"the plan is wrong about a temperature setting for {model}")
        if planned.effort != listed[model].default_effort:
            problems.append(f"{model} does not think at the planned level by default")
    if problems:
        raise ValueError("; ".join(problems))
    return found


def _write_report(out: Path, say: Callable[[str], None]) -> None:
    result = analyse(out)
    text = report(result)
    (out / "analysis.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    (out / "report.md").write_text(text, encoding="utf-8")
    say(text)


def rehearsal_of(plan: Plan) -> Plan:
    """The same plan with scripted models. They know the tasks, so this proves only plumbing."""

    return replace(
        plan,
        name=f"rehearsal of {plan.name}",
        models=AGENTS,
        judge_model=JUDGE,
        extractor_model=EXTRACTOR,
        prices={name: Price(0.1, 0.5) for name in (*AGENTS, JUDGE, EXTRACTOR)},
        limit_usd=1_000,  # Made-up prices and no real money, so the plan's limit means nothing.
        fits={},
        settings={},
        earlier_runs=(),
        without=(),
        picked=(),
        cost_correction={},
    )


def describe(plan: Plan) -> str:
    """The dry run: what would happen, and what it would cost."""

    costs = expected_costs(plan)
    tasks = len(plan.scenario_paths())
    runs = tasks * plan.repeats * len(plan.models)
    lines = [
        f"Plan: {plan.name}",
        f"  {tasks} tasks from {plan.tasks} x {plan.repeats} tries x {len(plan.models)} models = "
        f"{runs} runs per condition",
        f"  Models: {', '.join(plan.models)}",
        f"  Switchyard commit: {plan.switchyard or 'not chosen yet, so this plan cannot run'}",
        "",
        "Expected cost, corrected by what an earlier run really cost:"
        if plan.cost_correction
        else "Expected cost:",
    ]
    for name in plan.conditions:
        lines.append(f"  {CONDITIONS[name].title:<40} {runs:>4} runs   ${costs[name]:.2f}")
    for name in plan.detectors:
        lines.append(f"  {DETECTORS[name]:<40} {runs:>4} judged ${costs[name]:.2f}")
    lines += [
        f"  {'Total expected':<52} ${sum(costs.values()):.2f}",
        f"  {'Most it can cost (it stops before this)':<52} ${plan.limit_usd:.2f}",
    ]
    if plan.earlier_runs:
        lines.append(
            f"  {'  of which earlier runs have already spent':<52} ${spent_before(plan):.2f}"
        )
    return "\n".join(lines)
