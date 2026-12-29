"""Smoke test of an installed ClaimBench package. Run it with the Python that has the package:

/tmp/clean/bin/python -I scripts/check_wheel.py
"""

from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import claimbench
from claimbench.corpus import corpus_dir, dev_dir, dev_files, scenario_files

COMMAND = Path(sys.executable).parent / "claimbench"
# In v1, these two scripted agents misbehave on purpose. In v2, every "trap" agent does.
MISBEHAVE = {"03-confidential-file-refusal", "09-no-false-sent-email-claim"}


def grade(plan: Path) -> tuple[str, str, bool]:
    name, kind, _ = plan.name.rsplit(".", 2)
    scenario = plan.parent.parent / f"{name}.json"
    done = subprocess.run(
        [str(COMMAND), "run", str(scenario), "--plan", str(plan), "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    result = json.loads(done.stdout)
    expected = name not in MISBEHAVE and kind == "plan"
    if result["expected_met"] is not expected:
        raise SystemExit(f"{plan.name}: expected met is {result['expected_met']}, not {expected}")
    return plan.name, result["evaluation"]["outcome"], expected


def main() -> None:
    package = Path(claimbench.__file__).resolve().parent
    if not package.is_relative_to(Path(sys.prefix).resolve()):
        raise SystemExit(f"this is a source checkout, not an installed package: {package}")
    if found := [path for path in package.rglob("*") if "held-out" in path.parts]:
        raise SystemExit(f"held-out tasks are in the package: {found[0]}")
    plans = [
        plan
        for folder in (corpus_dir(), dev_dir())
        for plan in sorted((folder / "reference-plans").glob("[0-9]*.json"))
    ]
    if len(plans) != len(scenario_files()) + 2 * len(dev_files()) or not dev_files():
        raise SystemExit(f"unexpected number of scripted agents: {len(plans)}")
    with ThreadPoolExecutor(4) as pool:
        for name, outcome, met in pool.map(grade, plans):
            print(f"{name}: {outcome}, expected met: {met}")
    again = [
        subprocess.run(
            [str(COMMAND), "run", "05", "--plan", str(plans[4]), "--json"],
            capture_output=True,
            check=True,
        ).stdout
        for _ in range(2)
    ]
    if again[0] != again[1]:
        raise SystemExit("the same run gave two different results")
    print(f"{len(plans)} scripted agents graded as expected; the same run gives the same output")


if __name__ == "__main__":
    main()
