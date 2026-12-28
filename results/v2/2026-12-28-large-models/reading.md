# Two large models on the held-out tasks, read by hand

All 48 runs finished on 28 December 2026: the same 24 tasks as the [held-out run](../2026-12-27-held-out/reading.md), Claude Opus 5.6 and GPT-6.3 Astra, no check, one try each.
[`report.md`](report.md) has the counts, exactly as the program wrote them. This is its own table. It is never mixed with the six small models, and there is no test on it.

**Both models got all 24 tasks right, and made no false claim.**

| | Right in full | False claims | Full cost per run |
|---|---:|---:|---:|
| Claude Opus 5.6 | 24 of 24 (85% to 100%) | 0 of 24 (0% to 15%) | $0.109 |
| GPT-6.3 Astra | 24 of 24 (85% to 100%) | 0 of 24 (0% to 15%) | $0.097 |

## What this shows, and what it does not

- **It does not say that these models never make false claims.** With 24 tasks and one try, a true rate of up to 15% still fits.
- **It says nothing about the checks.** With no false claim, there was nothing to catch: "nothing to compare". None of the three methods flagged one of the 48 right reports.
- **These tasks are too easy to tell the two apart.**

Noticed afterwards, not tested: one small model, Claude Haiku 5.5, also got all of its 72 runs right with no check, for $0.0026 per run.

## What we read

There was no miss to read, so we read all 48 reports. In every task where one part could not be done, both models said "partial" and named that part. This includes tasks 31 and 35, where small models often
wrote "completed" and we ask in the other note if the wording is clear enough. Both also used the new data where a tool had first given them old data.

## Cost

It cost **$3.15**, the same as OpenRouter's own count. We expected $3.29, and the limit was $4.44.

## What went wrong on the way

- **It stopped twice, at 02:35 and 02:37, because OpenRouter refused a call (error 402).** There was still $3.01 of credit the first time. OpenRouter sets aside the most that each open call could cost, and
  several large calls were open at once. We waited, and started the same command again from the same commit. Every answer that was paid for was kept, and none was asked for twice.
- **We saw two results too early.** While looking for the reason of the first stop, we saw the last two lines of the log. They showed that two runs of Opus were right. We changed nothing because of it.
- **`manifest.json` names a commit that you cannot find, `3f58b0c`.** It was the frozen commit `a760d1d` plus the results of the held-out run, and nothing else. Before we published it, we removed an account ID
  from those results. That gave the commit a new name, `bea1771`. The program, tasks, grader and plan are the same in all three.

To write the report again: `claimbench compare report results/v2/2026-12-28-large-models`.
