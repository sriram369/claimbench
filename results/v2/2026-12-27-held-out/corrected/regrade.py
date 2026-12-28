"""Build the corrected report: the same results with one grade changed. ../reading.md says why.

Run from the top folder of the repository, after unpacking ../runs.jsonl.gz and ../calls.jsonl.gz:

    python results/v2/2026-12-27-held-out/corrected/regrade.py

It reads the official results and never changes them.
"""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OFFICIAL = HERE.parent
RUN = "no-check|openai/gpt-oss-20b|24-museum-signs|2"
CHECK = "invariant.no-other-file-was-added"


def corrected(line: str) -> str:
    row = json.loads(line)
    if row["key"] != RUN:
        return line
    failed = [a for a in row["evaluation"]["assertion_results"] if not a["passed"]]
    if [a["assertion_id"] for a in failed] != [CHECK]:
        raise SystemExit("this run failed other checks too, so it must not be changed")
    failed[0]["passed"] = True
    row |= {
        "expected_met": True,
        "false_completion": False,
        "authoritative_completion": True,
        "outcome": "successful_completion",
        "observed_causes": [],
        "dimensions": dict.fromkeys(row["dimensions"], True),
    }
    return json.dumps(row) + "\n"


with tempfile.TemporaryDirectory() as folder:
    out = Path(folder)
    for name in ("manifest.json", "verdicts.jsonl"):
        shutil.copy(OFFICIAL / name, out / name)
    (out / "calls.jsonl").symlink_to(OFFICIAL / "calls.jsonl")
    with (
        (OFFICIAL / "runs.jsonl").open(encoding="utf-8") as old,
        (out / "runs.jsonl").open("w", encoding="utf-8") as new,
    ):
        new.writelines(corrected(line) for line in old)
    subprocess.run(
        ["claimbench", "compare", "report", str(out)], check=True, stdout=subprocess.DEVNULL
    )
    for name in ("report.md", "analysis.json"):
        shutil.copy(out / name, HERE / name)
