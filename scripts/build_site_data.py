"""Turn a sweep directory into the static data the results site reads.

    python scripts/build_site_data.py results/2026-12-09

Writes web/public/data/<sweep>/summary.json, manifest.json, scenarios.json, and one small
JSON file per run under runs/, plus web/public/data/index.json listing every published sweep.
Run files keep only what the trace viewer shows; nothing here is required to reproduce a
result (runs.jsonl is the record).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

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
# The recorded false claim the home page and README walk through: (model, scenario number, repeat).
EXAMPLE = ("meta-llama/llama-3.1-8b-instruct", "01", 1)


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


def v2_places(folder: Path | None) -> dict[str, Any]:
    """The places for v2's numbers: all empty, or all filled from one finished held-out run.

    ``web/vite.config.ts`` refuses to build the site if some are filled and some are not.
    """

    if folder is None:
        found: dict[str, Any] = {"outcome": {"conditions": {}}, "detection": {"detectors": {}}}
        runs, findings = None, None
    else:
        found = json.loads((folder / "analysis.json").read_text())
        if Path(found["plan"]["tasks"]).name != "held-out":
            raise ValueError(f"{folder} is not a run of the held-out tasks")
        runs = {k: sum(r[k] for r in found["runs"].values()) for k in ("finished", "planned")}
        # The main result only, not the same sentences again for fewer models.
        main = (folder / "report.md").read_text().split("\n# The same totals without")[0]
        lines = main.splitlines()
        findings = [line[2:] for line in lines if line.startswith("- ")]

    def share(row: dict[str, Any] | None) -> dict[str, int] | None:
        return row and {"hits": row["hits"], "of": row["of"]}

    conditions, detectors = found["outcome"]["conditions"], found["detection"]["detectors"]
    return {
        "published": folder is not None,
        "source": folder and f"results/v2/{folder.name}",
        "runs": runs,
        "conditions": {
            name: {k: share(conditions.get(name, {}).get(k)) for k in ("false_claims", "success")}
            for name in CONDITIONS
        },
        "detectors": {
            name: {k: share(detectors.get(name, {}).get(k)) for k in ("caught", "false_alarms")}
            for name in DETECTORS
        },
        "findings": findings,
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
    if before is not None:
        print(build_proof(before, Path(args[0])))
