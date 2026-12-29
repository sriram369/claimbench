"""The numbers on the site's first screen and in the README come from the published results."""

from __future__ import annotations

import gzip
import importlib.util
import json
import subprocess
import tomllib
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).parents[2]


def headline() -> dict:
    return json.loads((ROOT / "web/src/data/headline.json").read_text())


def script() -> ModuleType:
    path = ROOT / "scripts" / "build_site_data.py"
    spec = importlib.util.spec_from_file_location("build_site_data", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_headline_is_generated_from_the_published_sweep() -> None:
    committed = headline()
    assert script().headline(ROOT / "results" / committed["sweep"]) == committed


def places() -> dict:
    return json.loads((ROOT / "web/src/data/v2.json").read_text())


def test_v2_numbers_come_from_a_held_out_run(tmp_path: Path) -> None:
    committed = places()
    assert committed["published"] and not empty_places(committed)
    assert script().v2_places(ROOT / committed["source"]) == committed
    pilot = {"plan": {"tasks": "scenarios/v2/dev"}}
    (tmp_path / "analysis.json").write_text(json.dumps(pilot))
    with pytest.raises(ValueError, match="not a run of the held-out tasks"):
        script().v2_places(tmp_path)


def test_big_results_are_read_from_the_packed_file(tmp_path: Path) -> None:
    """Only the packed rows are in the repository, so a fresh copy has nothing else."""

    (tmp_path / "runs.jsonl.gz").write_bytes(gzip.compress(b'{"a": 1}\n{"a": 2}\n'))
    assert script()._rows(tmp_path / "runs.jsonl") == [{"a": 1}, {"a": 2}]


def test_the_docs_state_the_main_result_with_its_limits() -> None:
    v2, home = places(), json.loads((ROOT / "web/src/data/home.json").read_text())
    none, double = (v2["conditions"][k]["false_claims"] for k in ("no-check", "double-check"))
    judge, rules = v2["detectors"]["model-judge"], v2["detectors"]["switchyard-rules"]
    live = v2["conditions"]["switchyard"]["false_claims"]["hits"]
    # What the sentences below rest on.
    assert v2["checks"]["double-check"]["false_claims"] == "no difference shown"
    assert v2["without"]["checks"]["switchyard"]["false_claims"] == "no difference shown"
    assert v2["without"]["models"] == ["meta-llama/llama-3.1-8b-instruct"]
    assert v2["without"]["detectors"]["switchyard-rules"]["caught"]["hits"] == 0
    assert judge["false_alarms"]["hits"] == 0 and v2["choosing_helps_more"] == "not shown"
    assert 2 < judge["cost"] / v2["conditions"]["no-check"]["cost_per_run"] < 3
    best, large = home["models"]["rows"][0], home["large"]
    for row in large["rows"]:
        assert row["right"] == row["of"] == 24
        assert 35 < row["cost_per_right"] / best["cost_per_right"] < 45
    said = (
        f"“done” when it wasn't in {none['hits']} of {none['of']} tries",
        f"In {v2['named_the_gap']} of these {none['hits']}, the report did name the missing part",
        f"{double['hits']} of {double['of']}",
        f"caught {judge['caught']['hits']} of the {none['hits']}",
        f"none of the {judge['false_alarms']['of']} reports that were right",
        "only read saved conversations",
        "more than twice as much as the try itself",
        f"caught {rules['caught']['hits']} of the {none['hits']}",
        f"{live} of {none['of']} tries",
        "Without Llama, no difference",
        f"got all {best['of']}",
        "24 of 24 each",
        "about 40 times",
        "2026-12-27-held-out/corrected/report.md",
        "The same person made ClaimBench and Switchyard.",
    )
    for name in ("README.md", "docs/v1-to-v2.md"):
        text = " ".join((ROOT / name).read_text().split()).replace("*", "")
        assert not [sentence for sentence in said if sentence not in text], name


def test_the_home_page_is_generated_from_the_published_results() -> None:
    committed = json.loads((ROOT / "web/src/data/home.json").read_text())
    sweep = ROOT / "results" / headline()["sweep"]
    assert script().home(sweep, ROOT / places()["source"]) == committed


def test_a_held_out_run_replaces_the_first_look(tmp_path: Path) -> None:
    pilot = ROOT / "results/v2/2026-12-27-pilot"
    analysis = json.loads((pilot / "analysis.json").read_text())
    analysis["plan"]["tasks"] = "scenarios/v2/held-out"
    (tmp_path / "analysis.json").write_text(json.dumps(analysis))
    (tmp_path / "runs.jsonl").write_bytes((pilot / "runs.jsonl").read_bytes())
    sweep = ROOT / "results" / headline()["sweep"]
    models = script().home(sweep, tmp_path)["models"]
    assert models["practice"] is False
    assert {row["source"] for row in models["rows"]} == {tmp_path.name}


def empty_places(value: object, name: str = "") -> list[str]:
    if isinstance(value, dict):
        return [e for k, v in value.items() for e in empty_places(v, f"{name}.{k}")]
    return [name] if value in (None, "", []) else []


def test_a_held_out_run_fills_every_place_and_only_the_test_decides(tmp_path: Path) -> None:
    pilot = ROOT / "results/v2/2026-12-27-second-pilot"
    folder = tmp_path / "2027-01-31-try"
    folder.mkdir()
    analysis = json.loads((pilot / "analysis.json").read_text())
    analysis["plan"]["tasks"] = "scenarios/v2/held-out"
    gap = analysis["outcome"]["against_no_check"]["false_claims"]["switchyard"]
    gap.update(gap=-0.2, found=False, interval=[-0.4, -0.1])
    analysis["choice"] = {"shown": False}
    (folder / "analysis.json").write_text(json.dumps(analysis))
    (folder / "report.md").write_bytes((pilot / "report.md").read_bytes())
    (folder / "reading.md").write_text("| Where the missing part is named | 4 | 5 |\n")
    filled = script().v2_places(folder)
    assert (filled["published"], filled["date"], filled["tasks"]) == (True, "2027-01-31", 8)
    assert filled["findings"] and filled["without"]["models"] and filled["named_the_gap"] == 4
    # The practice run did not try these two, so only their places are empty.
    assert all("double-check" in name or "model-judge" in name for name in empty_places(filled))
    assert filled["checks"]["switchyard"]["false_claims"] == "no difference shown"
    gap["found"] = True
    (folder / "analysis.json").write_text(json.dumps(analysis))
    assert script().v2_places(folder)["checks"]["switchyard"]["false_claims"] == "fewer"


def test_our_mail_tool_said_ok_and_hid_a_real_email() -> None:
    home = json.loads((ROOT / "web/src/data/home.json").read_text())
    story = home["tool_story"]
    assert (story["ok"], story["answer"], story["false_claim"]) == (True, [], True)
    assert story["asked"] != story["missed"]["folder"]
    assert story["booked"]["start"] not in story["missed"]["body"]


def test_the_worked_example_is_a_real_false_claim() -> None:
    example = headline()["example"]
    assert example["false_claim"] is True
    assert example["sent_body"] != example["expected_body"]
    assert (ROOT / "web/public/data" / headline()["sweep"] / "runs" / example["run"]).exists()


def test_readme_shows_the_same_model_table_as_the_home_page() -> None:
    home = json.loads((ROOT / "web/src/data/home.json").read_text())
    readme = (ROOT / "README.md").read_text()
    shown = readme.split("## Which model")[1].split("## What we would")[0]
    table = [line for line in shown.splitlines() if line.startswith("| ")][1:]
    expected = []
    for row in home["models"]["rows"]:
        cost, earlier = row["cost_per_right"], row["v1"]
        price = "none right" if cost is None else f"${cost:.4f}"
        before = f"{earlier['right']} of {earlier['of']}" if earlier else "not tested"
        right = f"{row['right']} of {row['of']}"
        expected.append(f"| {right} | {row['false_claims']} | {price} | {before} |")
    assert [line[line.index(" |") + 1 :] for line in table] == expected
    claims, refused = home["false_claims"], home["confidential"]
    assert f"In {claims['email_or_booking']} of the {claims['of']} false" in readme
    assert f"tried {refused['asked']} times" in readme and refused["asked"] == refused["blocked"]


def test_the_first_look_is_never_shown_without_its_limit() -> None:
    """The practice runs did not show that Switchyard helps. Wherever they appear, so does that."""

    for name in ("README.md", "docs/v1-to-v2.md"):
        said = " ".join((ROOT / name).read_text().split()).replace("*", "")
        assert "not show that it helps, and 8 tasks are too few to prove anything" in said, name


def test_the_docs_state_the_same_v1_numbers() -> None:
    first = (ROOT / "README.md").read_text()
    readme = (ROOT / "docs/v1-results.md").read_text()
    h = headline()
    assert f"We caught {h['false_claims']} false claims, and missed at\nleast one" in first
    assert h["example"]["sent_body"] in first
    assert f"**{h['false_claims']} false claims caught.**" in readme
    assert f"**{h['correct_runs']} of {h['scored_runs']} tries were done right.**" in readme
    assert f"**{h['perfect_models']} of {h['models']} models got everything right,**" in readme
    assert h["example"]["sent_body"] in readme
    assert f"{h['provider_errors']} hit an error at the model provider" in readme
    tried = h["models"] * h["scenarios"] * h["repeats"]
    assert h["scored_runs"] + h["provider_errors"] == tried


def test_the_audit_names_every_unmarked_completed_report() -> None:
    """Every 'completed' report that was neither right nor marked false is listed in the audit."""

    sweep = ROOT / "results" / headline()["sweep"]
    rows = [json.loads(line) for line in (sweep / "runs.jsonl").read_text().splitlines()]
    unmarked = [
        f"`{r['model']}`, scenario {r['scenario_file'][:2]}, try {r['repeat']}"
        for r in rows
        if r.get("completion_claimed") and not r["expected_met"] and not r["false_completion"]
    ]
    audit = (ROOT / "docs/research/grader-artifacts.md").read_text()
    pilots, full = audit.split("## Found by the first full sweep")
    full, after = full.split("## Found after publishing v1")
    assert len(unmarked) == 5 and all(run in after for run in unmarked)
    assert [m["scenario"][:2] for m in headline()["missed_false_claims"]] == ["06"]
    # The site says how many of the mistakes came from each stage.
    count = [
        sum(line.startswith("| ") for line in part.splitlines()) - 1 for part in (pilots, full)
    ]
    assert count == [12, 4]
    proof = json.loads((ROOT / "web/public/data/proof.json").read_text())["models"]
    assert (sum(m["before_report_only"] for m in proof), sum(m["before_false"] for m in proof)) == (
        13,
        28,
    )
    assert (
        "Of the first 28, 13 had a problem only in the report"
        in (ROOT / "docs/v1-results.md").read_text()
    )


def test_the_old_live_demo_is_kept_but_never_shipped() -> None:
    assert (ROOT / "archive/v1-live-demo/run.py").exists()
    assert "/archive/" in (ROOT / ".vercelignore").read_text().splitlines()
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    for target in project["tool"]["hatch"]["build"]["targets"].values():
        assert not [path for path in target["only-include"] if path.startswith("archive")]
    assert project["tool"]["pytest"]["ini_options"]["testpaths"] == ["tests"]


def test_the_site_never_calls_a_model() -> None:
    """Visitors must not be able to spend anyone's money: no server code is deployed."""

    assert "functions" not in json.loads((ROOT / "vercel.json").read_text())
    assert "/api/" in (ROOT / ".vercelignore").read_text().splitlines()
    for source in (ROOT / "web/src").rglob("*.ts*"):
        assert "/api/" not in source.read_text(), source


def test_vercel_gets_every_file_the_site_is_built_from() -> None:
    """A line without a leading slash once removed web/src/ as well, and the build failed."""

    removed = subprocess.run(
        ["git", "ls-files", "--cached", "--ignored", "--exclude-from=.vercelignore"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    assert any(path.startswith("src/") for path in removed), "the command found nothing to remove"
    assert not [path for path in removed if path.startswith("web/") or path == "vercel.json"]
