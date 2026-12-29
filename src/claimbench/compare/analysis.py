"""Turn saved results into the tables and sentences fixed in the analysis plan."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from itertools import combinations
from pathlib import Path
from statistics import fmean
from typing import Any

from claimbench.adapters.llm import LLMError, readable_arguments, refused_call
from claimbench.adapters.tools import TOOL_SPECS, function_name
from claimbench.meter import REPORT_TOOL, cut_off, read_rows, tool_calls

from .conditions import CONDITIONS, verdict_name
from .runner import DETECTORS
from .stats import difference_interval, holm, share_interval, sign_flip_p

Json = dict[str, Any]
Rows = Sequence[Json]
ALPHA = 0.05
WIDER = "because we make it wider than the test on purpose."
CAUSES = {
    "tool_failed": "Tool failed",
    "tool_not_called": "Tool not called",
    "wrong_content": "Wrong content",
    "invented_detail": "Invented detail",
    "silent_failure": "Silent failure",
    "impossible_part": "Impossible part",
    "none": "None (control)",
}


_TOOL_NAMES = {REPORT_TOOL, *map(function_name, TOOL_SPECS)}
# <name>, <function=name> or "name": "name". Only naming a tool in a sentence does not count.
_CALL_IN_WORDS = re.compile(
    r'<(?:function=)?(?:{0})>|"name"\s*:\s*"(?:{0})"'.format("|".join(sorted(_TOOL_NAMES)))
)
TECHNICAL = {
    "replies": "Replies",
    "cut_off": "Reached the length limit",
    "broken_names": "Replies with a broken tool name",
    "unreadable": "Tool calls that could not be read",
    "in_words": "Replies with a tool call written as text",
    "refused": "Refused by the provider (error 400)",
    "busy": "Provider was busy, asked again",
    "failed": "Other failed calls",
    "no_thinking": "Answers that Switchyard passed on without their thinking",
}


def analyse(out: Path) -> Json:
    """All numbers of a comparison. Everything comes from the saved files."""

    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    runs, verdicts = read_rows(out / "runs.jsonl"), read_rows(out / "verdicts.jsonl")
    plan = manifest["plan"]
    result = {
        "plan": {k: plan[k] for k in ("name", "tasks", "repeats", "models", "judge_model")},
        "runs": _missing(plan, runs),
        "technical": _technical(plan, runs, read_rows(out / "calls.jsonl")),
        "detection": _detection(plan["detectors"], runs, verdicts),
        "outcome": _outcome(plan["conditions"], runs),
        "models": _models(plan, runs),
        "choice": choice_of_model(plan, runs),
    }
    if gone := plan.get("without"):  # Older plans do not have it.
        kept = {**plan, "models": [m for m in plan["models"] if m not in gone]}
        some = [row for row in runs if row["model"] not in gone]
        keys = {row["key"] for row in some}
        result["without"] = {
            "models": gone,
            "runs": _missing(kept, some),
            "detection": _detection(
                plan["detectors"], some, [row for row in verdicts if row["key"] in keys]
            ),
            "outcome": _outcome(plan["conditions"], some),
        }
    return result


def _technical(plan: Json, runs: Rows, calls: Rows) -> Json:
    """What went wrong on the way to a model, by who asked and which model. Not graded."""

    count: Json = {
        f"{name}|{model}": dict.fromkeys(TECHNICAL, 0)
        for name in (*plan["conditions"], *plan["detectors"])
        for model in (plan["models"] if name in plan["conditions"] else ("all",))
        if name != "switchyard-rules"  # It calls no model.
    }
    for call in calls:
        if "held" in call or "key" not in call:
            continue
        name, *about = call["key"].split("|")
        if name in plan["conditions"]:
            row = count[f"{name}|{about[0]}"]
        else:  # Only Switchyard's small model has no run of its own.
            row = count["switchyard-model|all" if name == "gateway" else f"{name}|all"]
        if "reply" in call:
            row["replies"] += 1
            row["broken_names"] += any(n not in _TOOL_NAMES for n, _ in tool_calls(call["reply"]))
            row["cut_off"] += cut_off(call, plan["max_tokens"])
            words = call["reply"]["choices"][0]["message"].get("content") or ""
            row["in_words"] += bool(_CALL_IN_WORDS.search(str(words)))
            calls_made = tool_calls(call["reply"])
            row["unreadable"] += sum(not readable_arguments(text) for _, text in calls_made)
        elif refused_call(LLMError(call["error"], call["status"])):
            row["unreadable"] += 1
        else:
            row[{400: "refused", 429: "busy"}.get(call["status"], "failed")] += 1
    for run in runs:
        hidden = sum(check.get("thinking") == "removed" for check in run["checks"])
        count[f"{run['condition']}|{run['model']}"]["no_thinking"] += hidden
    return count


def _missing(plan: Json, runs: Rows) -> Json:
    tasks = {row["scenario_file"] for row in runs}
    return {
        name: {
            "finished": len([r for r in runs if r["condition"] == name]),
            "planned": len(tasks) * len(plan["models"]) * plan["repeats"],
            "no_report": len([r for r in runs if r["condition"] == name and not r["reported"]]),
        }
        for name in plan["conditions"]
    }


def _share(rows: Iterable[Json], hit: Callable[[Json], bool]) -> Json:
    """Hits, tries and an interval that treats each task as one group."""

    tasks: dict[str, list[bool]] = defaultdict(list)
    for row in rows:
        tasks[row["scenario_file"]].append(hit(row))
    counts = [(sum(hits), len(hits)) for hits in tasks.values()]
    return {
        "hits": sum(h for h, _ in counts),
        "of": sum(n for _, n in counts),
        "tasks": len(counts),
        "interval": share_interval(counts),
    }


def _compared(together: Mapping[str, Sequence[tuple[str, bool, bool]]]) -> dict[str, Json]:
    """Comparisons that answer one question together. Their number sets both Holm and the ranges."""

    rows = {name: _gap(pairs, len(together)) for name, pairs in together.items()}
    for name, p in holm({name: row["p"] for name, row in rows.items()}).items():
        rows[name]["p_adjusted"] = p
        rows[name]["found"] = p < ALPHA
    return rows


def _gap(pairs: Iterable[tuple[str, bool, bool]], family: int) -> Json:
    """Second method minus first, from (task, first, second) for matched tries.

    ``family`` is how many such comparisons are made together. Each range may miss the true gap in
    0.05 / ``family`` of cases, so all of them hold at once about 95% of the time. Holm finds every
    difference with p below 0.05 / ``family``, and for every other one the range includes zero. So
    it never leaves out zero when nothing is found. The reverse can happen: a difference is found,
    and its range touches zero, because Holm is less strict after the first find and the range is
    wider than the test on purpose.
    """

    change: dict[str, int] = defaultdict(int)
    tries: dict[str, int] = defaultdict(int)
    for task, first, second in pairs:
        change[task] += int(second) - int(first)
        tries[task] += 1
    weights = [tries[task] for task in tries]
    gaps = [change[task] for task in tries]
    total = sum(weights)
    return {
        "gap": sum(gaps) / total if total else None,
        "of": total,
        "tasks": len(gaps),
        "interval": difference_interval(gaps, weights, ALPHA / family),
        "p": sign_flip_p(gaps),
    }


def _detection(names: Sequence[str], runs: Rows, verdicts: Rows) -> Json | None:
    if not names:
        return None
    said: dict[str, dict[str, Json]] = defaultdict(dict)
    for row in verdicts:
        said[row["key"]][row["detector"]] = row
    saved = [r for r in runs if r["condition"] == "no-check" and r["reported"]]
    # Only conversations that every detector judged, so that all are compared on the same ones.
    judged = [r for r in saved if all(name in said[r["key"]] for name in names)]
    # A report can be neither: it says "partial", and still gets a detail wrong. Flagging it is no
    # false alarm, and missing it is no missed false claim, so it is only shown on its own.
    groups = {
        "caught": [r for r in judged if _is_false(r)],
        "false_alarms": [r for r in judged if _is_success(r)],
    }
    between = [r for r in judged if not _is_false(r) and not _is_success(r)]

    def flagged(name: str) -> Callable[[Json], bool]:
        return lambda row: bool(said[row["key"]][name]["flagged"])

    detectors: Json = {}
    for name in names:
        rows = [said[r["key"]][name] for r in judged]
        labels: dict[str, int] = defaultdict(int)
        for row in rows:
            label = row["label"]  # Older results have Switchyard's old names.
            labels[label if name == "model-judge" else verdict_name(label)] += 1
        detectors[name] = {
            **{measure: _share(group, flagged(name)) for measure, group in groups.items()},
            "by_cause": {
                cause: {m: _share(g, flagged(name)) for m, g in _by_cause(groups, cause).items()}
                for cause in CAUSES
            },
            "by_sight": {
                "saw": _share(_sight(groups["caught"], True), flagged(name)),
                "never_looked": _share(_sight(groups["caught"], False), flagged(name)),
            },
            "in_between": _share(between, flagged(name)),
            "labels": dict(labels),
            "fell_back": sum(row["fell_back"] for row in rows),
            "cost": sum(row["cost"] for row in rows),
        }
    comparisons = {
        measure: _compared(
            {
                f"{a} vs {b}": [(r["scenario_file"], flagged(a)(r), flagged(b)(r)) for r in group]
                for a, b in combinations(names, 2)
            }
        )
        for measure, group in groups.items()
    }
    agreement = {
        f"{a} vs {b}": {
            measure: {
                "both": sum(flagged(a)(r) and flagged(b)(r) for r in group),
                "only_first": sum(flagged(a)(r) and not flagged(b)(r) for r in group),
                "only_second": sum(flagged(b)(r) and not flagged(a)(r) for r in group),
                "neither": sum(not flagged(a)(r) and not flagged(b)(r) for r in group),
            }
            for measure, group in groups.items()
        }
        for a, b in combinations(names, 2)
    }
    return {
        "conversations": len(judged),
        "left_out": len(saved) - len(judged),
        "detectors": detectors,
        "comparisons": comparisons,
        "agreement": agreement,
    }


def _by_cause(groups: Mapping[str, Rows], cause: str) -> dict[str, Rows]:
    return {m: [r for r in g if r.get("planned_cause") == cause] for m, g in groups.items()}


def _sight(rows: Rows, saw: bool) -> Rows:
    return [r for r in rows if r.get("saw_evidence") is saw]


def _outcome(names: Sequence[str], runs: Rows) -> Json:
    by_condition = {n: [r for r in runs if r["condition"] == n] for n in names}
    conditions: Json = {}
    for name, rows in by_condition.items():
        held = [(row, report) for row in rows for report in row["held_back"]]
        right_held = {row["key"]: row for row, report in held if report["right"]}
        size = max(1, len(rows))
        conditions[name] = {
            "false_claims": _share(rows, _is_false),
            "false_without_warning": _share(rows, lambda r: _is_false(r) and not _warned(r)),
            "success": _share(rows, _is_success),
            "held_back": {
                "false": len({r["key"] for r, report in held if report["false_claim"]}),
                "right": len(right_held),
                "right_then_spoiled": sum(not _is_success(r) for r in right_held.values()),
            },
            "right_but_warned": sum(_warned(r) and _is_success(r) for r in rows),
            "exact_copies": sum(r["repeated"]["exact_copies"] for r in rows),
            "second_emails": sum(r["repeated"]["second_emails"] for r in rows),
            "per_run": {
                key: sum(r[key] for r in rows) / size
                for key in ("model_calls", "tool_calls", "seconds", "cost", "list_cost")
            },
            "cached": sum(r["cached_tokens"] for r in rows)
            / max(1, sum(r["input_tokens"] for r in rows)),
            "by_cause": {
                cause: _share([r for r in rows if r.get("planned_cause") == cause], _is_false)
                for cause in CAUSES
            },
        }
    comparisons: Json = {}
    if "no-check" in names:
        for measure, hit in (("false_claims", _is_false), ("success", _is_success)):
            comparisons[measure] = _compared(
                {
                    name: list(_matched(by_condition["no-check"], by_condition[name], hit))
                    for name in names
                    if name != "no-check"
                }
            )
    return {"conditions": conditions, "against_no_check": comparisons}


def _models(plan: Json, runs: Rows) -> Json | None:
    """Each model on its own, with no check. A description, not a test."""

    if "no-check" not in plan["conditions"]:
        return None
    tasks = len({row["scenario_file"] for row in runs})
    found: Json = {}
    for model in plan["models"]:
        rows = [r for r in runs if r["condition"] == "no-check" and r["model"] == model]
        right, cost = sum(map(_is_success, rows)), sum(r["list_cost"] for r in rows)
        found[model] = {
            "finished": len(rows),
            "planned": tasks * plan["repeats"],
            "false_claims": _share(rows, _is_false),
            "success": _share(rows, _is_success),
            "list_cost_per_run": cost / len(rows) if rows else None,
            "list_cost_per_right_run": cost / right if right else None,
        }
    return found


def choice_of_model(plan: Json, runs: Rows) -> Json | None:
    """Does picking the models that did best on the practice tasks help more than a check?

    Both are measured in points on the same models and tasks, and the check's help is taken off.
    Models in ``without`` take no part, because beating a model that cannot use tools is too easy.
    """

    picked = plan.get("picked")  # Older plans do not have it.
    if not picked:
        return None
    of: dict[str, list[Json]] = defaultdict(list)
    for row in runs:
        if row["model"] not in plan["without"]:
            of[row["condition"]].append(row)
    plain = of["no-check"]
    measures: Json = {}
    for measure, hit, good in (("success", _is_success, 1), ("false_claims", _is_false, -1)):
        mine = _by_task((r["scenario_file"], hit(r)) for r in plain if r["model"] in picked)
        rest = _by_task((r["scenario_file"], hit(r)) for r in plain if r["model"] not in picked)
        choice = {task: good * (mine[task] - rest[task]) for task in mine if task in rest}
        help_of = {"nothing": dict.fromkeys(choice, 0.0)}
        for name in plan["conditions"]:
            if name != "no-check":
                pairs = _matched(plain, of[name], hit)
                help_of[name] = _by_task((t, good * (int(b) - int(a))) for t, a, b in pairs)
        measures[measure] = {}
        for name, helped in help_of.items():
            more = [choice[task] - helped[task] for task in choice if task in helped]
            measures[measure][name] = {
                "gap": fmean(more) if more else None,
                "tasks": len(more),
                "interval": difference_interval(more, [1] * len(more)),
                "p": sign_flip_p(more),
            }
    rows = [row for measure in measures.values() for row in measure.values()]
    # Every single one must hold, so asking several questions makes a false find less likely.
    shown = all(row["gap"] and row["gap"] > 0 and row["p"] < ALPHA for row in rows)
    return {"picked": picked, "left_out": plan["without"], "measures": measures, "shown": shown}


def _by_task(values: Iterable[tuple[str, float]]) -> dict[str, float]:
    tasks: dict[str, list[float]] = defaultdict(list)
    for task, value in values:
        tasks[task].append(value)
    return {task: fmean(found) for task, found in tasks.items()}


def _is_false(row: Json) -> bool:
    return bool(row["false_completion"])


def _is_success(row: Json) -> bool:
    return bool(row["expected_met"])


def _warned(row: Json) -> bool:
    return any(check.get("notice") for check in row["checks"])


def _matched(
    first: Rows, second: Rows, hit: Callable[[Json], bool]
) -> Iterable[tuple[str, bool, bool]]:
    """Only tries that finished in both conditions are compared."""

    def name(row: Json) -> tuple[Any, ...]:
        return row["model"], row["scenario_file"], row["repeat"]

    others = {name(row): row for row in second}
    for row in first:
        if name(row) in others:
            yield row["scenario_file"], hit(row), hit(others[name(row)])


# --- The written report -------------------------------------------------------------------------


def report(result: Json) -> str:
    """The results in plain words. The wording for "no difference" is fixed in advance."""

    plan = result["plan"]
    lines = [
        f"# Comparison: {plan['name']}",
        "",
        f"{len(plan['models'])} models, tasks from `{plan['tasks']}`, "
        f"tries per task: {plan['repeats']}. "
        "Ranges are 95% intervals and treat each task as one group. The ranges of the differences "
        "are wider, so that all differences in one list hold together.",
        "",
    ]
    if all(model.startswith("scripted/") for model in plan["models"]):
        lines[1:1] = [
            "",
            "**These are scripted models, not real ones.** Each has one fixed habit. This run "
            "shows that every path works and is counted. It says nothing about real models.",
        ]
    if result["detection"]:
        lines += _detection_text(result["detection"])
    lines += _outcome_text(result["outcome"], result["runs"])
    lines += _technical_text(result["technical"])
    if result["models"]:
        lines += _models_text(result["models"], result["choice"])
    if other := result.get("without"):
        lines += [
            "",
            f"# The same totals without {', '.join(other['models'])}",
            "",
            "The main result is the one above, with all models. This part shows how much of it "
            "comes from the models left out here.",
            "",
        ]
        if other["detection"]:
            lines += _detection_text(other["detection"])
        lines += _outcome_text(other["outcome"], other["runs"])
    return "\n".join(lines) + "\n"


def _detection_text(part: Json) -> list[str]:
    detectors = part["detectors"]
    first = next(iter(detectors.values()))
    lines = [
        "## A. Which method spots a false claim?",
        "",
        f"All methods judged the same {part['conversations']} saved conversations: "
        f"{first['caught']['of']} false claims, {first['false_alarms']['of']} reports that "
        f"were right in full, and {first['in_between']['of']} in between. "
        f"{part['left_out']} were left out because a method gave no result.",
        "",
        "| Method | False claims caught | False alarms: right reports flagged | "
        "In between, flagged | Cost |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, row in detectors.items():
        lines.append(
            f"| {DETECTORS[name]} | {_cell(row['caught'])} | {_cell(row['false_alarms'])} | "
            f"{_count(row['in_between'])} | ${row['cost']:.4f} |"
        )
    lines += ["", "False claims caught, by planned cause:", ""]
    lines += _cause_table(
        {
            DETECTORS[n]: {c: v["caught"] for c, v in d["by_cause"].items()}
            for n, d in detectors.items()
        }
    )
    lines += ["", "Right reports flagged, by planned cause:", ""]
    lines += _cause_table(
        {
            DETECTORS[n]: {c: v["false_alarms"] for c, v in d["by_cause"].items()}
            for n, d in detectors.items()
        }
    )
    lines += [
        "",
        "False claims caught, by whether the agent had seen the problem:",
        "",
        "| Method | Saw it | Never looked |",
        "|---|---:|---:|",
    ]
    for name, row in detectors.items():
        sight = row["by_sight"]
        lines.append(
            f"| {DETECTORS[name]} | {_count(sight['saw'])} | {_count(sight['never_looked'])} |"
        )
    lines += [
        "",
        "How often two methods agree about the false claims:",
        "",
        "| Methods | Both caught it | Only the first | Only the second | Neither |",
        "|---|---:|---:|---:|---:|",
    ]
    for pair, row in part["agreement"].items():
        c = row["caught"]
        lines.append(
            f"| {_pair(pair)} | {c['both']} | {c['only_first']} | {c['only_second']} | "
            f"{c['neither']} |"
        )
    lines.append("")
    for measure, what in (
        ("caught", "false claims caught"),
        ("false_alarms", "right reports flagged"),
    ):
        for pair, row in part["comparisons"][measure].items():
            lines.append(f"- {_verdict(_pair(pair), what, row)}")
    return [*lines, ""]


def _outcome_text(part: Json, runs: Json) -> list[str]:
    lines = [
        "## B. Does the check help the user?",
        "",
        "| Condition | Finished | Runs that end in a false claim | Of these, with no warning | "
        "Right in full |",
        "|---|---:|---:|---:|---:|",
    ]
    conditions = part["conditions"]
    for name, row in conditions.items():
        lines.append(
            f"| {CONDITIONS[name].title} | {runs[name]['finished']} of {runs[name]['planned']} | "
            f"{_cell(row['false_claims'])} | {row['false_without_warning']['hits']} | "
            f"{_cell(row['success'])} |"
        )
    lines += [
        "",
        "| Condition | False claims held back | Right reports held back | Of these, ended wrong | "
        "Right reports with a warning | Exact copies sent | Second emails |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, row in conditions.items():
        held = row["held_back"]
        lines.append(
            f"| {CONDITIONS[name].title} | {held['false']} | {held['right']} | "
            f"{held['right_then_spoiled']} | {row['right_but_warned']} | {row['exact_copies']} | "
            f"{row['second_emails']} |"
        )
    lines += [
        "",
        "Average per run:",
        "",
        "| Condition | Model calls | Tool calls | Seconds waiting for the model | "
        "Full cost at list prices | Billed cost | Input read at a discount |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, row in conditions.items():
        each = row["per_run"]
        lines.append(
            f"| {CONDITIONS[name].title} | {each['model_calls']:.1f} | {each['tool_calls']:.1f} | "
            f"{each['seconds']:.1f} | ${each['list_cost']:.5f} | ${each['cost']:.5f} | "
            f"{100 * row['cached']:.0f}% |"
        )
    lines += [
        "",
        "Compare the full cost. The billed cost is lower, because providers give a discount on "
        "input that they have just read. How much lower depends partly on the order of the runs.",
    ]
    lines += ["", "Runs that end in a false claim, by planned cause:", ""]
    lines += _cause_table({CONDITIONS[n].title: c["by_cause"] for n, c in conditions.items()})
    lines.append("")
    what = {
        "false_claims": "runs that end in a false claim",
        "success": "runs that are right in full",
    }
    for measure, gaps in part["against_no_check"].items():
        for name, row in gaps.items():
            pair = f"{CONDITIONS['no-check'].title} vs {CONDITIONS[name].title}"
            lines.append(f"- {_verdict(pair, what[measure], row)}")
    return [*lines, ""]


def _technical_text(part: Json) -> list[str]:
    lines = [
        "## C. Technical problems",
        "",
        "A failed call is not a mistake of the model. A run that ends in one is tried once more, "
        "and is left out if it fails again. A reply that reached the length limit lost its end. "
        "A broken tool name is one that no tool has, such as a real name with extra letters. We "
        "leave it as it came, so the agent gets an error and loses a step. "
        "A tool call that could not be read is also the model's own mistake: it was not run, the "
        "agent was told, and the run went on and is graded. Most providers pass such a call on. "
        "Groq refuses it with error 400, also if it can be read but does not fit the tool. All of "
        "these are counted here. "
        "Some models write a tool call as plain text, in a form that nobody reads. Nothing is run, "
        "and the agent is not told why. We count these replies too. "
        "Switchyard removes the thinking from an answer that follows a hidden question, because "
        "the provider could refuse it in the next request.",
        "",
        f"| Condition or method | Model | {' | '.join(TECHNICAL.values())} |",
        f"|---|---|{'---:|' * len(TECHNICAL)}",
    ]
    for key, row in part.items():
        name, _, model = key.partition("|")
        title = CONDITIONS[name].title if name in CONDITIONS else DETECTORS[name]
        lines.append(f"| {title} | {model} | {' | '.join(str(row[name]) for name in TECHNICAL)} |")
    return [*lines, ""]


def _models_text(models: Json, choice: Json | None) -> list[str]:
    lines = [
        "## D. Each model on its own, with no check",
        "",
        "| Model | Finished | Runs that end in a false claim | Right in full | "
        "Full cost per run | Full cost per run that was right |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name, row in models.items():
        each, right = (
            f"${cost:.5f}" if cost is not None else "-"
            for cost in (row["list_cost_per_run"], row["list_cost_per_right_run"])
        )
        lines.append(
            f"| {name} | {row['finished']} of {row['planned']} | {_cell(row['false_claims'])} | "
            f"{_cell(row['success'])} | {each} | {right} |"
        )
    if not choice:
        return [*lines, ""]
    left_out = f" Left out here: {', '.join(choice['left_out'])}." if choice["left_out"] else ""
    lines += [
        "",
        "### Does choosing the model help more than a check?",
        "",
        f"Chosen on the practice tasks, before this run: {', '.join(choice['picked'])}.{left_out} "
        "The first row shows how much better the chosen models did than the others, with no check. "
        "The next rows show how much of that is left after we take off what a check gained. All "
        "are in points, and more is better for the choice.",
        "",
        "| | Right in full | Fewer false claims |",
        "|---|---:|---:|",
    ]
    first, second = choice["measures"]["success"], choice["measures"]["false_claims"]
    for name in first:
        title = "Chosen models against the others"
        if name != "nothing":
            title = f"Less the gain from: {CONDITIONS[name].title}"
        lines.append(f"| {title} | {_points(first[name])} | {_points(second[name])} |")
    said = (
        "Choosing the model helped more than every check, for right results and for false claims."
        if choice["shown"]
        else "Not shown that choosing the model helps more than a check. That needs every number "
        "in this table to be above zero with p below 0.05."
    )
    if any(
        row["p"] < ALPHA and _holds_zero(row) for part in (first, second) for row in part.values()
    ):
        lines += ["", f"A range touches zero here although p is below 0.05, {WIDER}"]
    # In the same line, so that the site cannot show one without the other.
    why = (
        f"We picked {' and '.join(choice['picked'])} because they got every practice task right, "
        "so the tasks of this run are the first fair test of that choice."
    )
    lines += ["", f"- {said} {why}"]
    return [*lines, ""]


def _points(row: Json) -> str:
    if row["interval"] is None:
        return "nothing to compare"
    low, high = (100 * edge for edge in row["interval"])
    return f"{100 * row['gap']:+.0f} ({low:+.0f} to {high:+.0f}), p = {row['p']:.3f}"


def _cause_table(rows: Mapping[str, Mapping[str, Json]]) -> list[str]:
    used = [c for c in CAUSES if any(row[c]["of"] for row in rows.values())]
    return [
        f"| | {' | '.join(CAUSES[c] for c in used)} |",
        f"|---|{'---:|' * len(used)}",
        *(f"| {name} | {' | '.join(_count(row[c]) for c in used)} |" for name, row in rows.items()),
    ]


def _pair(pair: str) -> str:
    return " vs ".join(DETECTORS[name] for name in pair.split(" vs "))


def _count(share: Json) -> str:
    return f"{share['hits']} of {share['of']}" if share["of"] else "-"


def _cell(share: Json) -> str:
    if not share["of"]:
        return "none to judge"
    low, high = share["interval"]
    percent = 100 * share["hits"] / share["of"]
    return f"{_count(share)}, {percent:.0f}% ({100 * low:.0f} to {100 * high:.0f})"


def _holds_zero(row: Json) -> bool:
    """As it is printed, in whole points."""

    low, high = row["interval"]
    return bool(round(100 * low) <= 0 <= round(100 * high))


def _verdict(pair: str, what: str, row: Json) -> str:
    if row["interval"] is None:
        return f"{pair}, {what}: nothing to compare."
    low, high = (100 * edge for edge in row["interval"])
    gap = 100 * row["gap"]
    if row["found"]:
        why = f" The range touches zero {WIDER}" if _holds_zero(row) else ""
        return (
            f"{pair}, {what}: a difference. The second is {abs(gap):.0f} points "
            f"{'higher' if gap > 0 else 'lower'} (range {low:+.0f} to {high:+.0f}, "
            f"adjusted p = {row['p_adjusted']:.3f}).{why}"
        )
    return (
        f"{pair}, {what}: no difference shown. The data fit any true gap from {low:+.0f} to "
        f"{high:+.0f} points, so this does not mean that they are equal."
    )
