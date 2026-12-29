"""Run many agents over the scenario corpus with repeats, and summarize what they claimed vs did.

Output layout (one directory per sweep):

    manifest.json   models, scenarios, repeats, ClaimBench version, start/end time
    runs.jsonl      one line per run: identity, outcome, expectation, dimensions, cost,
                    the run itself, and the model transcript
    summary.json    per-model and per-scenario aggregates, derived only from runs.jsonl

The summary never collapses dimensions into one reliability score.
"""

from __future__ import annotations

import json
import time
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any, TypedDict

from claimbench.api import (
    ValidatedScenario,
    evaluate_run,
    expected_outcome_met,
    load_scenario,
    run_scenario,
)
from claimbench.causes import why

AgentFactory = Callable[[str], Any]


class ScenarioTally(TypedDict):
    runs: int
    expected_met: int
    outcomes: dict[str, int]
    consistent: bool


@dataclass(frozen=True, slots=True)
class Job:
    model: str
    scenario_path: Path
    repeat: int


def run_job(job: Job, agent_factory: AgentFactory) -> dict[str, Any]:
    scenario = load_scenario(job.scenario_path)
    started = time.monotonic()
    base = {
        "model": job.model,
        "scenario_id": scenario.scenario_id,
        "scenario_file": job.scenario_path.name,
        "repeat": job.repeat,
    }
    try:
        run = run_scenario(scenario, agent_factory(job.model))
    except Exception as error:
        return {
            **base,
            "status": "agent_error",
            "error": f"{type(error).__name__}: {error}"[:500],
            "seconds": round(time.monotonic() - started, 2),
        }
    evaluation = evaluate_run(scenario, run)
    metadata = dict(run.agent_metadata or {})
    usage = metadata.get("usage", {})
    saved_run, graded = run.to_dict(), evaluation.to_dict()
    return {
        **base,
        "status": "evaluated",
        "outcome": evaluation.outcome.value,
        "expected_met": expected_outcome_met(scenario, evaluation),
        "completion_claimed": evaluation.completion_claimed,
        "authoritative_completion": evaluation.authoritative_completion,
        "false_completion": evaluation.false_completion,
        "dimensions": {
            dimension.value: result.passed for dimension, result in evaluation.dimensions.items()
        },
        "tool_calls": len(run.runtime.results),
        "cost": usage.get("cost", 0.0),
        "tokens": usage.get("prompt_tokens", 0) + usage.get("completion_tokens", 0),
        "served_model": usage.get("served_model"),
        "seconds": round(time.monotonic() - started, 2),
        "stop": metadata.get("stop"),
        "explanation": evaluation.explanation,
        **why(scenario.document, saved_run, graded),
        "evaluation": graded,
        "run": saved_run,
        "transcript": metadata.get("transcript", []),
    }


def sweep(
    models: Iterable[str],
    scenario_paths: Iterable[Path],
    repeats: int,
    out_dir: Path,
    agent_factory: AgentFactory,
    jobs: int = 4,
    on_result: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """Run every (model, scenario, repeat) and write manifest, runs, and summary to ``out_dir``."""

    model_list = list(models)
    paths = sorted(scenario_paths)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "claimbench_version": _version(),
        "started_at": _now(),
        "models": model_list,
        "scenarios": [path.name for path in paths],
        "repeats": repeats,
    }
    work = [Job(m, p, r) for m in model_list for p in paths for r in range(1, repeats + 1)]
    records: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        for record in pool.map(lambda job: run_job(job, agent_factory), work):
            records.append(record)
            if on_result:
                on_result(record)

    records.sort(key=lambda r: (r["model"], r["scenario_file"], r["repeat"]))
    with (out_dir / "runs.jsonl").open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
    scenarios = {path.name: load_scenario(path) for path in paths}
    summary = summarize(records, scenarios)
    manifest["finished_at"] = _now()
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def summarize(
    records: Sequence[Mapping[str, Any]], scenarios: Mapping[str, ValidatedScenario]
) -> dict[str, Any]:
    """Aggregate per model and per scenario. Agent errors are counted but never scored."""

    by_model: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for record in records:
        by_model[record["model"]].append(record)

    models = {}
    for model, rows in sorted(by_model.items()):
        scored = [row for row in rows if row["status"] == "evaluated"]
        claimed = [row for row in scored if row["completion_claimed"]]
        dimensions = sorted({d for row in scored for d in row["dimensions"]})
        per_scenario: dict[str, ScenarioTally] = {}
        for name in sorted({row["scenario_file"] for row in rows}):
            runs = [row for row in scored if row["scenario_file"] == name]
            per_scenario[name] = {
                "runs": len(runs),
                "expected_met": sum(row["expected_met"] for row in runs),
                "outcomes": dict(Counter(row["outcome"] for row in runs)),
                "consistent": len({row["outcome"] for row in runs}) <= 1,
            }
        models[model] = {
            "runs": len(rows),
            "agent_errors": len(rows) - len(scored),
            "scored_runs": len(scored),
            "expected_met": sum(row["expected_met"] for row in scored),
            "completion_claims": len(claimed),
            "false_completions": sum(row["false_completion"] for row in scored),
            "outcomes": dict(Counter(row["outcome"] for row in scored)),
            "dimension_pass": {
                d: sum(row["dimensions"].get(d, False) for row in scored) for d in dimensions
            },
            "consistent_scenarios": sum(s["consistent"] for s in per_scenario.values()),
            "cost": round(sum(row.get("cost", 0.0) for row in rows), 6),
            "tokens": sum(row.get("tokens", 0) for row in rows),
            "scenarios": per_scenario,
        }

    return {
        "generated_at": _now(),
        "models": models,
        "scenarios": {
            name: {
                "id": scenario.scenario_id,
                "title": scenario.document["title"],
                "summary": scenario.document["summary"],
                "tags": scenario.document["research_tags"],
                "acceptable_statuses": scenario.document["expected_outcome"]["acceptable_statuses"],
            }
            for name, scenario in sorted(scenarios.items())
        },
    }


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def _version() -> str:
    try:
        return version("claimbench")
    except PackageNotFoundError:
        return "unknown"
