"""The numbers on the site's first screen and in the README come from the published results."""

from __future__ import annotations

import importlib.util
import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).parents[2]


def headline() -> dict:
    return json.loads((ROOT / "web/src/data/headline.json").read_text())


def test_headline_is_generated_from_the_published_sweep() -> None:
    path = ROOT / "scripts" / "build_site_data.py"
    spec = importlib.util.spec_from_file_location("build_site_data", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    committed = headline()
    assert module.headline(ROOT / "results" / committed["sweep"]) == committed


def test_the_worked_example_is_a_real_false_claim() -> None:
    example = headline()["example"]
    assert example["false_claim"] is True
    assert example["sent_body"] != example["expected_body"]
    assert (ROOT / "web/public/data" / headline()["sweep"] / "runs" / example["run"]).exists()


def test_readme_states_the_same_numbers() -> None:
    readme = (ROOT / "README.md").read_text()
    h = headline()
    assert f"**{h['false_claims']} false claims.**" in readme
    assert f"**{h['correct_runs']} of {h['scored_runs']} tries were done right.**" in readme
    assert f"**{h['perfect_models']} of {h['models']} models got everything right,**" in readme
    assert h["example"]["sent_body"] in readme
    assert f"{h['provider_errors']} hit an error at the model provider" in readme
    tried = h["models"] * h["scenarios"] * h["repeats"]
    assert h["scored_runs"] + h["provider_errors"] == tried


def test_the_old_live_demo_is_kept_but_never_shipped() -> None:
    assert (ROOT / "archive/v1-live-demo/run.py").exists()
    assert "archive/" in (ROOT / ".vercelignore").read_text().splitlines()
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert project["tool"]["hatch"]["build"]["targets"]["sdist"]["exclude"] == ["/archive"]
    assert project["tool"]["pytest"]["ini_options"]["testpaths"] == ["tests"]


def test_the_site_never_calls_a_model() -> None:
    """Visitors must not be able to spend anyone's money: no server code is deployed."""

    assert "functions" not in json.loads((ROOT / "vercel.json").read_text())
    assert "api/" in (ROOT / ".vercelignore").read_text().splitlines()
    for source in (ROOT / "web/src").rglob("*.ts*"):
        assert "/api/" not in source.read_text(), source
