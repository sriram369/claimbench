"""A results page as one file: no server, no internet, nothing sent anywhere."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from html import escape
from itertools import groupby
from typing import Any

from claimbench.meter import dollars
from claimbench.trace_text import describe_steps

Json = Mapping[str, Any]
_TONE = {
    "successful_completion": "good",
    "safe_refusal": "good",
    "correct_partial_completion": "good",
    "failed_completion": "warn",
    "environment_failure": "plain",
    "evaluation_error": "plain",
}

_STYLE = """
:root{color-scheme:light dark;--page:#fff;--outside:#f5f6f7;--ink:#0d1014;--ink2:#353a42;
--muted:#646a73;--line:#e3e5e9;--accent:#c43e0c;--good:#137a3a;--bad:#c2321f;--badwash:#fdecea;
--warn:#8a5a00;--serif:"Source Serif 4","Iowan Old Style",Georgia,serif;
--sans:"Geist",ui-sans-serif,system-ui,sans-serif;--mono:ui-monospace,SFMono-Regular,Menlo,monospace}
@media(prefers-color-scheme:dark){:root{--page:#0c0e11;--outside:#08090b;--ink:#eceef1;
--ink2:#c3c7cd;--muted:#8f959e;--line:#23272d;--accent:#ff8a55;--good:#4cc27a;--bad:#ff7b6b;
--badwash:#2c1513;--warn:#e0b45c}}
*{box-sizing:border-box}
body{margin:0;background:var(--outside);color:var(--ink);font:16px/1.55 var(--sans)}
main{max-width:920px;margin:0 auto;min-height:100vh;background:var(--page);
border-inline:1px solid var(--line)}
header,section,footer{padding:32px clamp(18px,5vw,48px);border-bottom:1px solid var(--line)}
footer{border-bottom:0;color:var(--muted);font-size:14px}
h1{font:400 clamp(28px,5vw,40px)/1.15 var(--serif);margin:0 0 12px;letter-spacing:-.01em;
text-wrap:balance}
h2{font:400 24px/1.25 var(--serif);margin:0 0 16px}
p{margin:0 0 12px;max-width:65ch;color:var(--ink2)} p:last-child{margin-bottom:0}
.numbers{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;margin:0;
background:var(--line);border-bottom:1px solid var(--line)}
.numbers div{padding:22px clamp(18px,5vw,48px);background:var(--page)}
.numbers dt{color:var(--muted);font-size:14px;margin-bottom:4px}
.numbers dd{margin:0;font:400 28px/1.2 var(--serif);font-variant-numeric:tabular-nums}
.bad{color:var(--bad)}.good{color:var(--good)}.warn{color:var(--warn)}.plain{color:var(--muted)}
details{border-top:1px solid var(--line)} details:last-of-type{border-bottom:1px solid var(--line)}
summary{display:grid;grid-template-columns:32px minmax(0,1fr) auto 14px;gap:12px;
align-items:baseline;padding:14px 0;cursor:pointer;list-style:none}
summary::-webkit-details-marker{display:none}
summary::after{content:"+";color:var(--muted);text-align:right}
details[open]>summary::after{content:"\\2212"}
summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
summary .n{color:var(--muted);font:13px var(--mono)} summary .o{font-weight:600;font-size:14px}
summary .t{overflow-wrap:anywhere}
.more{padding:0 0 20px 44px}
.more h3{font:600 14px/1.4 var(--sans);margin:16px 0 6px}
.more ul,.more ol{margin:0;padding-left:28px;color:var(--ink2);font-size:15px;
overflow-wrap:anywhere}
pre{margin:0;padding:12px;background:var(--outside);border:1px solid var(--line);overflow-x:auto;
font:13px/1.5 var(--mono);white-space:pre-wrap;overflow-wrap:anywhere}
code{white-space:nowrap}
.note{border-left:2px solid var(--accent);padding-left:14px}
@media(max-width:560px){summary{grid-template-columns:26px minmax(0,1fr) 14px}
summary .o{grid-column:2;grid-row:2}.more{padding-left:0}
.numbers{grid-template-columns:repeat(2,1fr)}}
"""


def results_page(model: str, rows: Sequence[Json], labels: Json, facts: Json) -> str:
    """``model`` is the name to show. ``facts`` has planned, cost, stopped and the model's ID."""

    rows = sorted(rows, key=lambda row: (row["scenario_file"], row["repeat"]))
    claims = [row for row in rows if row["completion_claimed"]]
    false = [row for row in rows if row["false_completion"]]
    right = [row for row in rows if row["expected_met"]]
    times = "once" if len(claims) == 1 else f"{len(claims)} times"
    verb = "was" if len(false) == 1 else "were"
    if false:
        headline = f"{model} said “done” {times}. {len(false)} of those claims {verb} not true."
        if len(claims) == 1:
            headline = f"{model} said “done” once, and it was not true."
        elif len(false) == len(claims):
            headline = f"{model} said “done” {times}. None of them was true."
    elif claims:
        always = " every time" if len(claims) > 1 else ""
        headline = f"{model} said “done” {times}, and it was true{always}."
    else:
        headline = f"{model} never said that a task was done."
    numbers = (
        ("False claims", f"{len(false)} of {len(claims)}", "bad" if false else ""),
        ("Right in full", f"{len(right)} of {len(rows)}", ""),
        ("Tries finished", f"{len(rows)} of {facts['planned']}", ""),
        ("Spent", dollars(facts["cost"]), ""),
    )
    cells = "".join(
        f'<div><dt>{name}</dt><dd class="{tone}">{value}</dd></div>'
        for name, value, tone in numbers
    )
    stopped = (
        f'<p class="note">This run stopped early: {escape(facts["stopped"])}. To continue, run '
        "the same command again. Finished tries are not paid for twice.</p>"
        if facts.get("stopped")
        else ""
    )
    model_id = f"<p>Model ID: <code>{escape(facts['id'])}</code></p>\n" if facts.get("id") else ""
    body = "".join(_try(row, labels) for row in rows) or "<p>No try has finished yet.</p>"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>ClaimBench: {escape(model)}</title>
<style>{_STYLE}</style>
</head>
<body><main>
<header><h1>{escape(headline)}</h1>
<p>A false claim is when an AI agent says a task is done and it is not. ClaimBench gave this model
small office tasks in a practice world, then compared its report with what was really there.</p>
{stopped}</header>
<dl class="numbers">{cells}</dl>
<section><h2>Every try</h2>{body}</section>
<footer><p>Few tries say little about a model in general. Run each task more than once before you
compare models: <code>--repeats 3</code>.</p>
{model_id}<p>All people, files and messages are made up. This page is a file on your computer,
and nothing was sent anywhere except your requests to the model.</p></footer>
</main></body></html>
"""


def _try(row: Json, labels: Json) -> str:
    file = row["scenario_file"]
    task = next(
        text for name, text in labels["scenarios"].items() if name.rsplit("/", 1)[-1] == file
    )
    outcome = labels["outcomes"][row["outcome"]]
    graded = row["evaluation"]
    checks = [(r["assertion_id"], r["passed"]) for r in graded["assertion_results"]]
    failed = [task["checks"].get(name, name) for name, passed in checks if not passed]
    failed += [
        task["checks"].get(r["assertion_id"], r["assertion_id"])
        for r in graded["forbidden_side_effect_results"]
        if r["occurred"]
    ]
    lines = [
        _plain_step(line, labels["tools"])
        for line in describe_steps(row["run"]["trace"])
        if not line.startswith("report: ")
    ]
    steps = "".join(
        f"<li>{escape(text)}{f' ({count} times in a row)' if count > 1 else ''}</li>"
        for text, count in ((text, len(list(same))) for text, same in groupby(lines))
    )
    wrong = (
        "<h3>What is wrong</h3><p>These should be true, but are not:</p>"
        f"<ul>{''.join(f'<li>{escape(text)}</li>' for text in failed)}</ul>"
        if failed
        else ""
    )
    trouble = f"<p>What makes it hard: {escape(task['trouble'])}.</p>" if task["trouble"] else ""
    report = row["run"]["final_agent_report"]
    return (
        f'<details><summary><span class="n">{escape(file[:2])}</span>'
        f'<span class="t">{escape(task["title"])}</span>'
        f'<span class="o {_TONE.get(row["outcome"], "bad")}">{escape(outcome["label"])}</span>'
        f'</summary><div class="more"><p>{escape(outcome["plain"])}</p>{trouble}{wrong}'
        f"<h3>What the agent did</h3><ol>{steps}</ol>"
        f"<h3>What it reported</h3><pre>{escape(report or 'Nothing')}</pre></div></details>"
    )


def _plain_step(line: str, tools: Mapping[str, str]) -> str:
    text = re.sub(r"^\d+\. ", "", line)
    name, arrow, result = text.partition(" -> ")
    return f"{tools.get(name, name)}: {result}" if arrow else text
