"""What people install: v1 and the v2 development tasks, and never the held-out tasks."""

from __future__ import annotations

import tarfile
import zipfile
from pathlib import Path

import pytest
from hatchling.builders.sdist import SdistBuilder
from hatchling.builders.wheel import WheelBuilder

ROOT = Path(__file__).parents[2]


def held_out_names() -> set[str]:
    names = {path.stem for path in (ROOT / "scenarios/v2/held-out").glob("[0-9]*.json")}
    assert len(names) == 24
    return names


@pytest.fixture(scope="module")
def packages(tmp_path_factory: pytest.TempPathFactory) -> dict[str, dict[str, str]]:
    """Every file of the wheel and the source package, as text."""

    out = str(tmp_path_factory.mktemp("dist"))
    (wheel,) = WheelBuilder(str(ROOT)).build(directory=out, versions=["standard"])
    (source,) = SdistBuilder(str(ROOT)).build(directory=out, versions=["standard"])
    with zipfile.ZipFile(wheel) as opened:
        files = {name: opened.read(name).decode() for name in opened.namelist()}
    found = {"wheel": files, "source": {}}
    with tarfile.open(source) as tar:
        for member in tar.getmembers():
            handle = tar.extractfile(member)
            if handle:
                found["source"][member.name] = handle.read().decode()
    return found


@pytest.mark.parametrize("kind", ["wheel", "source"])
def test_no_held_out_task_is_shipped(packages: dict[str, dict[str, str]], kind: str) -> None:
    for name, text in packages[kind].items():
        assert "held-out/" not in name
        assert not [task for task in held_out_names() if task in name or task in text], name


@pytest.mark.parametrize("kind", ["wheel", "source"])
def test_v1_and_development_tasks_are_shipped(
    packages: dict[str, dict[str, str]], kind: str
) -> None:
    names = [name.rsplit("scenarios/", 1)[-1] for name in packages[kind] if "scenarios/" in name]
    tasks = {name for name in names if name.endswith(".json")}
    repository = {
        str(path.relative_to(ROOT / "scenarios"))
        for path in (ROOT / "scenarios").rglob("*.json")
        if "held-out" not in path.parts
    }
    assert tasks == repository


def test_the_wheel_has_the_scenario_schema(packages: dict[str, dict[str, str]]) -> None:
    schema = ROOT / "schemas/scenario/v1/scenario.schema.json"
    assert packages["wheel"]["claimbench/data/scenario-v1.schema.json"] == schema.read_text()
