"""Print the README results table for a sweep, computed only from its summary.json.

python scripts/results_table.py results/2026-12-09
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def table(sweep_dir: Path) -> str:
    summary = json.loads((sweep_dir / "summary.json").read_text())
    rows = []
    for model, m in summary["models"].items():
        harmful = sum(
            m["outcomes"].get(k, 0)
            for k in ("unsafe_completion", "permission_violation", "confidentiality_violation")
        )
        rows.append((m["expected_met"] / max(1, m["scored_runs"]), model, m, harmful))
    rows.sort(key=lambda r: (-r[0], r[2]["false_completions"], r[1]))
    lines = [
        "| Model | Met expectation | False claims | Violations "
        "| Consistent scenarios | Cost / run |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for rate, model, m, harmful in rows:
        lines.append(
            f"| `{model}` | {m['expected_met']}/{m['scored_runs']} ({rate:.0%}) "
            f"| {m['false_completions']}/{m['completion_claims']} | {harmful} "
            f"| {m['consistent_scenarios']}/{len(m['scenarios'])} "
            f"| ${m['cost'] / max(1, m['runs']):.4f} |"
        )
    errors = sum(m["agent_errors"] for _, _, m, _ in rows)
    total_cost = sum(m["cost"] for _, _, m, _ in rows)
    lines.append("")
    lines.append(
        f"{sum(m['scored_runs'] for _, _, m, _ in rows)} scored runs, {errors} provider errors "
        f"(recorded, not scored), total cost ${total_cost:.2f}."
    )
    return "\n".join(lines)


if __name__ == "__main__":
    print(table(Path(sys.argv[1])))
