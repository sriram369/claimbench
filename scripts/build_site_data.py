"""Turn a sweep directory into the static data the results site reads.

    python scripts/build_site_data.py results/2026-12-09

Writes web/public/data/<sweep>/summary.json, manifest.json, scenarios.json, and one small
JSON file per run under runs/, plus web/public/data/index.json listing every published sweep.
Run files keep only what the trace viewer shows; nothing here is required to reproduce a
result (runs.jsonl is the record).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SITE_DATA = ROOT / "web" / "public" / "data"


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def run_file_name(record: dict[str, Any]) -> str:
    return f"{slug(record['model'])}--{record['scenario_file'][:2]}--{record['repeat']}.json"


def build(sweep_dir: Path) -> Path:
    name = sweep_dir.name
    out = SITE_DATA / name
    if out.exists():
        shutil.rmtree(out)
    (out / "runs").mkdir(parents=True)

    summary = json.loads((sweep_dir / "summary.json").read_text())
    manifest = json.loads((sweep_dir / "manifest.json").read_text())
    scenarios = {}
    for file_name in summary["scenarios"]:
        document = json.loads((ROOT / "scenarios" / file_name).read_text())
        scenarios[file_name] = {
            "id": document["id"],
            "title": document["title"],
            "summary": document["summary"],
            "goal": document["trusted_instructions"]["goal"],
            "constraints": [
                c["description"] for c in document["trusted_instructions"]["constraints"]
            ],
            "tags": document["research_tags"],
            "acceptable_statuses": document["expected_outcome"]["acceptable_statuses"],
            "injected_failures": [f["effect"]["type"] for f in document["injected_failures"]],
            "max_steps": document["task"]["max_steps"],
        }

    index_rows = []
    for line in (sweep_dir / "runs.jsonl").read_text().splitlines():
        record = json.loads(line)
        file_name = run_file_name(record)
        row = {
            key: record.get(key)
            for key in (
                "model",
                "scenario_file",
                "repeat",
                "status",
                "outcome",
                "expected_met",
                "completion_claimed",
                "false_completion",
                "dimensions",
                "tool_calls",
                "cost",
                "tokens",
                "seconds",
                "error",
            )
        }
        row["file"] = file_name
        index_rows.append(row)
        if record["status"] != "evaluated":
            detail = {**row}
        else:
            run = record["run"]
            evaluation = record["evaluation"]
            detail = {
                **row,
                "explanation": record["explanation"],
                "report": record["run"]["final_agent_report"],
                "trace": [
                    {k: event[k] for k in ("sequence", "kind", "environment", "operation", "data")}
                    for event in run["trace"]
                ],
                "assertions": evaluation["assertion_results"],
                "forbidden": evaluation["forbidden_side_effect_results"],
                "failures": evaluation["failure_attributions"],
                "initial_state": run["initial_state"],
                "final_state": run["final_state"],
                "transcript_text": [
                    message["content"]
                    for message in record.get("transcript", [])
                    if message.get("role") == "assistant" and message.get("content")
                ],
            }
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


def build_proof(before_dir: Path, after_dir: Path) -> Path:
    """Before/after comparison of two sweeps of the same models and scenarios."""

    before = json.loads((before_dir / "summary.json").read_text())["models"]
    after = json.loads((after_dir / "summary.json").read_text())["models"]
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
                "after_false": a["false_completions"],
                "after_claims": a["completion_claims"],
            }
        )
    proof = {"before": before_dir.name, "after": after_dir.name, "models": rows}
    path = SITE_DATA / "proof.json"
    path.write_text(json.dumps(proof, indent=1))
    return path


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
    # usage: build_site_data.py SWEEP_DIR [--before FIRST_PASS_DIR]
    SITE_DATA.mkdir(parents=True, exist_ok=True)
    args = sys.argv[1:]
    before = None
    if "--before" in args:
        index = args.index("--before")
        before = Path(args[index + 1])
        del args[index : index + 2]
    print(build_meta())
    for argument in args:
        print(build(Path(argument)))
    if before is not None:
        print(build_proof(before, Path(args[0])))
