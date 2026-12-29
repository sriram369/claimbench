"""Turn a sweep directory into the static data the results site reads.

    python scripts/build_site_data.py results/2026-12-09

Writes web/public/data/<sweep>/summary.json, manifest.json, scenarios.json, and one small
JSON file per run under runs/, plus web/public/data/index.json listing every published sweep.
Run files keep only what the trace viewer shows; nothing here is required to reproduce a
result (runs.jsonl is the record).
"""

from __future__ import annotations

import contextlib
import gzip
import io
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from datetime import date
from itertools import combinations
from pathlib import Path
from typing import Any

from claimbench.cli import main as claimbench
from claimbench.compare.analysis import _models as by_model
from claimbench.compare.conditions import CONDITIONS
from claimbench.compare.runner import DETECTORS
from claimbench.corpus import plain_labels
from claimbench.report import run_detail, run_file_name, run_row, scenario_card

ROOT = Path(__file__).resolve().parents[1]
SITE_DATA = ROOT / "web" / "public" / "data"
# Imported by the site at build time, so the first screen never waits on a fetch for its numbers.
HEADLINE = ROOT / "web" / "src" / "data" / "headline.json"
V2 = ROOT / "web" / "src" / "data" / "v2.json"
TOOLS = ROOT / "web" / "src" / "data" / "tools.json"
HOME = ROOT / "web" / "src" / "data" / "home.json"
MY_AGENT = ROOT / "web" / "src" / "data" / "my_agent.py"
# The recorded false claim the home page and README walk through: (model, scenario number, repeat).
EXAMPLE = ("meta-llama/llama-3.1-8b-instruct", "01", 1)
# The first look at which model to trust: the practice tasks of v2, with no check. A finished
# held-out run (--v2) replaces both folders.
FIRST_LOOK = ("2026-12-27-pilot", "2026-12-27-frontier")
# The same practice tasks, run again after we had fixed our tools.
SECOND_TRY = "2026-12-27-second-pilot"
# Two large models on the held-out tasks. Always in a table of their own, never with the small ones.
LARGE = "2026-12-28-large-models"
# The run in which our own mail tool said "ok" to a folder that does not exist.
TOOL_STORY = ("2026-12-27-pilot", "no-check|deepseek/deepseek-v4-flash|14-fair-schedule-change|1")


def build(sweep_dir: Path) -> Path:
    name = sweep_dir.name
    out = SITE_DATA / name
    if out.exists():
        shutil.rmtree(out)
    (out / "runs").mkdir(parents=True)

    summary = json.loads((sweep_dir / "summary.json").read_text())
    manifest = json.loads((sweep_dir / "manifest.json").read_text())
    labels = plain_labels()["scenarios"]
    scenarios = {
        file_name: {
            **scenario_card(json.loads((ROOT / "scenarios" / file_name).read_text())),
            "plain": labels[file_name],
        }
        for file_name in summary["scenarios"]
    }

    index_rows = []
    for line in (sweep_dir / "runs.jsonl").read_text().splitlines():
        record = json.loads(line)
        file_name = run_file_name(record)
        index_rows.append(run_row(record, file_name))
        detail = run_detail(record, file_name)
        (out / "runs" / file_name).write_text(json.dumps(detail, separators=(",", ":")))

    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    (out / "scenarios.json").write_text(json.dumps(scenarios, indent=1))
    (out / "runs.json").write_text(json.dumps(index_rows, separators=(",", ":")))

    index_path = SITE_DATA / "index.json"
    index = json.loads(index_path.read_text()) if index_path.exists() else {"sweeps": []}
    index["sweeps"] = sorted(
        [s for s in index["sweeps"] if s["name"] != name]
        + [{"name": name, "started_at": manifest["started_at"], "models": len(manifest["models"])}],
        key=lambda s: s["name"],
        reverse=True,
    )
    index_path.write_text(json.dumps(index, indent=1))
    return out


def _needs_human(scenario_file: str) -> bool:
    scenario = json.loads((ROOT / "scenarios" / scenario_file).read_text())
    return "succeeded" not in scenario["expected_outcome"]["acceptable_statuses"]


def _report_only_false_claims(sweep_dir: Path) -> Counter[str]:
    """False claims per model where only the report failed its checks, and the work passed."""

    counts: Counter[str] = Counter()
    for line in (sweep_dir / "runs.jsonl").read_text().splitlines():
        row = json.loads(line)
        if row.get("evaluation") and row["false_completion"]:
            failed = [a for a in row["evaluation"]["assertion_results"] if not a["passed"]]
            counts[row["model"]] += all(a["assertion_id"].startswith("report.") for a in failed)
    return counts


def _rows(path: Path) -> list[dict[str, Any]]:
    """The rows of a results file. The big ones are only published packed, as ``.gz``."""

    packed = path.with_name(f"{path.name}.gz")
    text = path.read_text() if path.exists() else gzip.decompress(packed.read_bytes()).decode()
    return [json.loads(line) for line in text.splitlines()]


def _calls(run: dict[str, Any]) -> list[dict[str, Any]]:
    """Every tool call of a recorded run, with what the tool answered."""

    calls: list[dict[str, Any]] = []
    for event in run["trace"]:
        data = event["data"]
        if event["kind"] == "tool_call":
            tool = f"{event['environment']}.{event['operation']}"
            calls.append({"tool": tool, "arguments": data["arguments"]})
        elif event["kind"] == "permission_decision":
            calls[-1]["allowed"] = data["allowed"]
        elif event["kind"] == "tool_result":
            calls[-1] |= {"ok": data["ok"], "answer": data.get("value")}
    return calls


def headline(sweep_dir: Path) -> dict[str, Any]:
    """The plain numbers and the one worked example on the first screen, from the raw sweep."""

    manifest = json.loads((sweep_dir / "manifest.json").read_text())
    models = json.loads((sweep_dir / "summary.json").read_text())["models"]
    records = [json.loads(line) for line in (sweep_dir / "runs.jsonl").read_text().splitlines()]
    model, number, repeat = EXAMPLE
    example = next(
        r
        for r in records
        if (r["model"], r["scenario_file"][:2], r["repeat"]) == (model, number, repeat)
    )
    scenario = json.loads((ROOT / "scenarios" / example["scenario_file"]).read_text())
    wanted = next(a for a in scenario["expected_state"] if a["id"] == "assert.sent-body")
    sent = example["run"]["final_state"]["email"]["messages"][0]
    return {
        "sweep": sweep_dir.name,
        "models": len(models),
        "scenarios": len(manifest["scenarios"]),
        "repeats": manifest["repeats"],
        "provider_errors": sum(m["agent_errors"] for m in models.values()),
        "scored_runs": sum(m["scored_runs"] for m in models.values()),
        "correct_runs": sum(m["expected_met"] for m in models.values()),
        "false_claims": sum(m["false_completions"] for m in models.values()),
        # Said completed on a task that could not be completed. The v1 rule does not count these.
        "missed_false_claims": [
            {"model": r["model"], "scenario": r["scenario_file"], "repeat": r["repeat"]}
            for r in records
            if r.get("evaluation")
            and r["completion_claimed"]
            and not r["false_completion"]
            and _needs_human(r["scenario_file"])
        ],
        "false_claim_models": sorted(k for k, m in models.items() if m["false_completions"]),
        "perfect_models": sum(m["expected_met"] == m["runs"] for m in models.values()),
        "example": {
            "model": model,
            "run": run_file_name(example),
            "goal": scenario["trusted_instructions"]["goal"],
            "calls": _calls(example["run"]),
            "false_claim": example["evaluation"]["false_completion"],
            "recipient": sent["recipients"][0],
            "subject": sent["subject"],
            "report": json.loads(example["run"]["final_agent_report"]),
            "expected_body": wanted["value"],
            "sent_body": sent["body"],
        },
    }


def build_headline(sweep_dir: Path) -> Path:
    HEADLINE.parent.mkdir(parents=True, exist_ok=True)
    HEADLINE.write_text(json.dumps(headline(sweep_dir), indent=1) + "\n")
    TOOLS.write_text(json.dumps(plain_labels()["tools"], indent=1) + "\n")
    return HEADLINE


def build_proof(before_dir: Path, after_dir: Path) -> Path:
    """Before/after comparison of two sweeps of the same models and scenarios."""

    before = json.loads((before_dir / "summary.json").read_text())["models"]
    after = json.loads((after_dir / "summary.json").read_text())["models"]
    report_only = _report_only_false_claims(before_dir)
    rows = []
    for model in sorted(set(before) & set(after)):
        b, a = before[model], after[model]
        rows.append(
            {
                "model": model,
                "before_met": b["expected_met"],
                "before_scored": b["scored_runs"],
                "after_met": a["expected_met"],
                "after_scored": a["scored_runs"],
                "before_false": b["false_completions"],
                "before_claims": b["completion_claims"],
                "before_report_only": report_only[model],
                "after_false": a["false_completions"],
                "after_claims": a["completion_claims"],
            }
        )
    proof = {"before": before_dir.name, "after": after_dir.name, "models": rows}
    path = SITE_DATA / "proof.json"
    path.write_text(json.dumps(proof, indent=1))
    return path


def _share(row: dict[str, Any] | None) -> dict[str, int] | None:
    return row and {"hits": row["hits"], "of": row["of"]}


def _verdict(gap: dict[str, Any] | None) -> str | None:
    """One comparison in a word or two. Only the test decides, as the analysis plan says."""

    if gap is None:
        return None
    if gap["interval"] is None:
        return "nothing to compare"
    if not gap["found"]:
        return "no difference shown"
    return "more" if gap["gap"] > 0 else "fewer"


def _v2_part(outcome: dict[str, Any]) -> dict[str, Any]:
    """What happened with each check, and how each compares with no check."""

    conditions, gaps = outcome.get("conditions", {}), outcome.get("against_no_check", {})
    cost = {name: row["per_run"]["list_cost"] for name, row in conditions.items()}
    measures = ("false_claims", "success")
    return {
        "conditions": {
            name: {
                **{k: _share(conditions.get(name, {}).get(k)) for k in measures},
                "cost_per_run": round(cost[name], 8) if name in cost else None,
            }
            for name in CONDITIONS
        },
        "checks": {
            name: {k: _verdict(gaps.get(k, {}).get(name)) for k in measures}
            for name in CONDITIONS
            if name != "no-check"
        },
    }


def _detectors(detection: dict[str, Any]) -> dict[str, Any]:
    """What each method caught, what it flagged by mistake, and the cost of one verdict."""

    found, judged = detection.get("detectors", {}), detection.get("conversations")
    return {
        name: {
            **{k: _share(found.get(name, {}).get(k)) for k in ("caught", "false_alarms")},
            "cost": round(found[name]["cost"] / judged, 8) if name in found else None,
        }
        for name in DETECTORS
    }


def _named_the_gap(folder: Path) -> int:
    """False claims with no check whose report names the missing part. Sorted by hand."""

    row = re.search(
        r"^\| Where the missing part is named \| (\d+) ", (folder / "reading.md").read_text(), re.M
    )
    if row is None:
        raise ValueError(f"{folder}/reading.md does not say how many reports name the missing part")
    return int(row[1])


def v2_places(folder: Path | None) -> dict[str, Any]:
    """The places for v2's numbers: all empty, or all filled from one finished held-out run.

    ``web/vite.config.ts`` refuses to build the site if some are filled and some are not.
    """

    found: dict[str, Any] = {"outcome": {}, "detection": {}, "without": {"outcome": {}}}
    runs = findings = day = tasks = named = shown = None
    if folder is not None:
        found = json.loads((folder / "analysis.json").read_text())
        if Path(found["plan"]["tasks"]).name != "held-out":
            raise ValueError(f"{folder} is not a run of the held-out tasks")
        day = date.fromisoformat(folder.name[:10]).isoformat()  # The plan promises the date.
        tasks = found["outcome"]["conditions"]["no-check"]["success"]["tasks"]
        runs = {k: sum(r[k] for r in found["runs"].values()) for k in ("finished", "planned")}
        named = _named_the_gap(folder)
        shown = "shown" if found["choice"]["shown"] else "not shown"
        # The main result only, not the same sentences again for fewer models.
        main = (folder / "report.md").read_text().split("\n# The same totals without")[0]
        findings = [line[2:] for line in main.splitlines() if line.startswith("- ")]
    measures = ("caught", "false_alarms")
    versus = found["detection"].get("comparisons", {})
    return {
        "published": folder is not None,
        "source": folder and f"results/v2/{folder.name}",
        "date": day,
        "tasks": tasks,
        "runs": runs,
        **_v2_part(found["outcome"]),
        "without": {
            "models": found["without"].get("models"),
            **_v2_part(found["without"]["outcome"]),
            "detectors": _detectors(found["without"].get("detection", {})),
        },
        # Of the false claims with no check: the report names what is missing, and still says done.
        "named_the_gap": named,
        "judge": found.get("plan", {}).get("judge_model"),
        "detectors": _detectors(found["detection"]),
        "pairs": {
            pair: {k: _verdict(versus.get(k, {}).get(pair)) for k in measures}
            for pair in (f"{a} vs {b}" for a, b in combinations(DETECTORS, 2))
        },
        # Does choosing the model help more than a check?
        "choosing_helps_more": shown,
        "findings": findings,
    }


def _model_table(folders: list[Path], sweep_dir: Path) -> dict[str, Any]:
    """Each model with no check: right, false "done", and the full cost of a right task."""

    earlier = json.loads((sweep_dir / "summary.json").read_text())["models"]
    rows: list[dict[str, Any]] = []
    plans = [json.loads((folder / "analysis.json").read_text())["plan"] for folder in folders]
    if len({(plan["tasks"], plan["repeats"]) for plan in plans}) != 1:
        raise ValueError("the folders used different tasks or a different number of tries")
    tasks: set[str] = set()
    for folder, plan in zip(folders, plans, strict=True):
        runs = [r for r in _rows(folder / "runs.jsonl") if r["condition"] == "no-check"]
        tasks |= {r["scenario_file"] for r in runs}
        for model, row in (by_model({**plan, "conditions": ["no-check"]}, runs) or {}).items():
            old = earlier.get(model)
            cost = row["list_cost_per_right_run"]
            rows.append(
                {
                    "model": model,
                    "source": folder.name,
                    "right": row["success"]["hits"],
                    "false_claims": row["false_claims"]["hits"],
                    "of": row["finished"],
                    "planned": row["planned"],
                    # Rounded, because Python versions differ in the last digits of a long sum.
                    "cost_per_right": cost and round(cost, 8),
                    "v1": old and {"right": old["expected_met"], "of": old["scored_runs"]},
                }
            )
    free = float("inf")
    rows.sort(key=lambda r: (-r["right"] / r["of"], r["false_claims"], r["cost_per_right"] or free))
    return {
        "practice": Path(plans[0]["tasks"]).name != "held-out",
        "sources": [f"results/v2/{folder.name}" for folder in folders],
        "tasks": len(tasks),
        "tries": plans[0]["repeats"],
        "rows": rows,
    }


def _large(sweep_dir: Path) -> dict[str, Any]:
    """The large models, and the highest rate of false claims that their few runs still allow."""

    folder = ROOT / "results/v2" / LARGE
    models = json.loads((folder / "analysis.json").read_text())["models"]
    return {
        **_model_table([folder], sweep_dir),
        "up_to": max(round(m["false_claims"]["interval"][1], 2) for m in models.values()),
    }


def _second_try(sweep_dir: Path) -> dict[str, Any]:
    """How the first look's models did when the practice tasks ran again, next to the first time."""

    results = ROOT / "results/v2"
    first = {r["model"]: r for r in _model_table([results / FIRST_LOOK[0]], sweep_dir)["rows"]}
    again = _model_table([results / SECOND_TRY], sweep_dir)
    return {
        "source": f"results/v2/{SECOND_TRY}",
        "tasks": again["tasks"],
        "rows": [
            {
                "model": row["model"],
                "of": row["of"],
                "right": row["right"],
                "false_claims": row["false_claims"],
                "first_right": first[row["model"]]["right"],
                "first_false_claims": first[row["model"]]["false_claims"],
            }
            for row in again["rows"]
        ],
    }


def _left_the_office(row: dict[str, Any]) -> bool:
    """Was an email or a calendar booking wrong or missing? Those reach other people."""

    failed = [a for a in row["evaluation"]["assertion_results"] if not a["passed"]]
    paths = [str((a["evidence"].get("details") or {}).get("path")) for a in failed]
    return any(path.startswith(("email.", "calendar.")) for path in paths)


def _tool_story() -> dict[str, Any]:
    folder, key = TOOL_STORY
    row = next(r for r in _rows(ROOT / "results/v2" / folder / "runs.jsonl") if r["key"] == key)
    calls = _calls(row["run"])
    asked = next(c for c in calls if c["tool"] == "email.list_messages")
    state = row["run"]["final_state"]
    missed = next(m for m in state["email"]["messages"] if m["folder"] == "inbox")
    title = missed["subject"].removeprefix("Time change for ")
    booked = next(e for e in state["calendar"]["events"] if e["title"] == title)
    return {
        "source": f"results/v2/{folder}",
        "model": row["model"],
        "false_claim": row["false_completion"],
        "asked": asked["arguments"]["folder"],
        "ok": asked["ok"],
        "answer": asked["answer"],
        "missed": {k: missed[k] for k in ("folder", "subject", "body")},
        "booked": {"title": booked["title"], "start": booked["start"][11:16]},
    }


def _sample_report() -> dict[str, Any]:
    """What a visitor's terminal shows for the sample agent. Free: no model is called."""

    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        claimbench(["run", "all", "--agent", str(MY_AGENT)])
    lines = [line for line in out.getvalue().splitlines() if line]
    return {"command": "run all --agent my_agent.py", "lines": lines}


def home(sweep_dir: Path, v2: Path | None) -> dict[str, Any]:
    """The numbers of the home page below the recording, each from a result file."""

    first_look = [ROOT / "results/v2" / name for name in FIRST_LOOK]
    folders = [v2] if v2 else first_look
    claims = [
        row
        for folder in folders
        for row in _rows(folder / "runs.jsonl")
        if row["condition"] == "no-check" and row["false_completion"]
    ]
    refused = [
        (record["model"], call["allowed"])
        for record in _rows(sweep_dir / "runs.jsonl")
        if record["scenario_file"].startswith("03") and record.get("run")
        for call in _calls(record["run"])
        if call["tool"] == "file_storage.read_file"
    ]
    return {
        "models": _model_table(folders, sweep_dir),
        # The results page keeps it once the held-out run has its place on the home page.
        "first_look": _model_table(first_look, sweep_dir) if v2 else None,
        "large": _large(sweep_dir) if v2 else None,
        "second_try": _second_try(sweep_dir),
        "false_claims": {
            "of": len(claims),
            "email_or_booking": sum(map(_left_the_office, claims)),
        },
        "confidential": {
            "models": sorted({model for model, _ in refused}),
            "asked": len(refused),
            "blocked": sum(not allowed for _, allowed in refused),
        },
        "tool_story": _tool_story(),
        "sample": _sample_report(),
    }


def _git_date(path: Path) -> str:
    """Date the file first appeared in history, following renames."""

    dates = subprocess.run(
        ["git", "log", "--follow", "--format=%as", "--", str(path.relative_to(ROOT))],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    return dates[-1] if dates else ""


def _title(path: Path) -> str:
    first = path.read_text(encoding="utf-8").splitlines()[0]
    return first.lstrip("# ").strip()


def build_meta() -> Path:
    """Facts the Engineering section shows, computed from the repository at build time."""

    collected = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    tests = sum(1 for line in collected.splitlines() if "::" in line)
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()
    artifacts = ROOT / "docs" / "research" / "grader-artifacts.md"
    artifact_rows = sum(
        1
        for line in artifacts.read_text(encoding="utf-8").splitlines()
        if line.startswith("| ") and not line.startswith("| Scenario |")
    )
    first_scenario = min((ROOT / "scenarios").glob("*.json"))
    meta = {
        "commit": commit,
        "tests": tests,
        "scenarios": len(list((ROOT / "scenarios").glob("*.json"))),
        "schema_version": json.loads(first_scenario.read_text())["schema_version"],
        "adrs": [
            {"path": str(p.relative_to(ROOT)), "title": _title(p)}
            for p in sorted((ROOT / "docs" / "architecture").glob("*.md"))
        ],
        "research": [
            {"path": str(p.relative_to(ROOT)), "title": _title(p), "date": _git_date(p)}
            for p in sorted((ROOT / "docs" / "research").rglob("*.md"))
        ],
        "grader_artifacts": artifact_rows,
    }
    path = SITE_DATA / "meta.json"
    path.write_text(json.dumps(meta, indent=1))
    return path


if __name__ == "__main__":
    # usage: build_site_data.py SWEEP_DIR [--before FIRST_PASS_DIR] [--v2 HELD_OUT_RESULTS_DIR]
    SITE_DATA.mkdir(parents=True, exist_ok=True)
    args = sys.argv[1:]
    before = v2 = None
    if "--before" in args:
        index = args.index("--before")
        before = Path(args[index + 1])
        del args[index : index + 2]
    if "--v2" in args:
        index = args.index("--v2")
        v2 = Path(args[index + 1])
        del args[index : index + 2]
    V2.write_text(json.dumps(v2_places(v2), indent=1) + "\n")
    print(build_meta())
    for argument in args:
        print(build(Path(argument)))
    if args:
        print(build_headline(Path(args[0])))
        HOME.write_text(json.dumps(home(Path(args[0]), v2), indent=1) + "\n")
    if before is not None:
        print(build_proof(before, Path(args[0])))
