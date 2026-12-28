# The v2 comparison

Can an extra check stop AI agents from saying "done" when they are not? These files say exactly what will be
run. **The held-out run is finished:** [what we saw, read by hand](../results/v2/2026-12-27-held-out/reading.md) and
[its counts](../results/v2/2026-12-27-held-out/report.md). Two large models then did the same tasks with no check:
[what we saw](../results/v2/2026-12-28-large-models/reading.md).

The steps before it: the pilot on the practice tasks,
[what we saw, read by hand](../results/v2/2026-12-27-pilot/reading.md) and
[its counts](../results/v2/2026-12-27-pilot/report.md). It does not show that Switchyard helps, and eight tasks are too few to prove
anything. Two large models then did the same tasks with no check:
[what we saw](../results/v2/2026-12-27-frontier/reading.md). Last came a dress rehearsal for the held-out run, with fixed tools and a newer Switchyard. Everything worked, and
it does not show that Switchyard helps either: [what we saw](../results/v2/2026-12-27-second-pilot/reading.md).

Two earlier tries of the pilot were stopped early, and both are published as they were. In
[the first](../results/v2/2026-12-27-pilot-stopped), one model never received its tools. In
[the second](../results/v2/2026-12-27-pilot-stopped-2), a provider refused a broken tool call, and our rule would have left that run out. The plan
lists [what changed after the first](../docs/research/v2-analysis-plan.md#changes-after-the-stopped-first-try) and
[after the second](../docs/research/v2-analysis-plan.md#change-after-the-stopped-second-try).

| File | What it is |
|---|---|
| [`smoke.json`](smoke.json), [`smoke-switchyard.json`](smoke-switchyard.json), [`smoke-gpt-oss.json`](smoke-gpt-oss.json) | Before the pilot: one task for each model, to see that everything arrives as it should. Not a measurement |
| [`pilot.json`](pilot.json) | Stage 1: a small run on the development tasks |
| [`frontier.json`](frontier.json) | Two large models on the same tasks, with no check. A first impression, never mixed with the six small ones |
| [`second-pilot.json`](second-pilot.json) | Stage 3, finished: a dress rehearsal for the held-out run, with the new Switchyard version, the fixed tools and real models |
| [`held-out.json`](held-out.json) | Stage 5, finished: the real comparison, on tasks we never tuned on |
| [`large-models.json`](large-models.json) | Optional, finished. The two large models on the same tasks as stage 5, with no check. It has its own table and is never mixed with the six small ones |
| [`frozen/FROZEN.json`](frozen/FROZEN.json) | Stage 4, finished: a fingerprint of the program, tasks, grader, plans and analysis. The held-out run refused to start if one of these files had changed. Frozen a second time on 2026-12-27, before any held-out task was run, after [a fix to the ranges](../docs/research/v2-analysis-plan.md#change-after-we-tried-the-report-on-made-up-results) |
| [`rehearsal.md`](rehearsal.md) | The pilot plan with **scripted** models. It proves the counting, and says nothing about real models |

How we will measure, count and report is in [the analysis plan](../docs/research/v2-analysis-plan.md). How the
program works is in [ADR 0006](../docs/architecture/0006-comparison-harness.md).

```bash
claimbench compare plan comparison/pilot.json                    # the plan and its cost; free
claimbench compare rehearse comparison/pilot.json --out /tmp/r   # scripted models; free
claimbench compare run comparison/pilot.json --out results/NAME  # real models; asks before it spends
```

The last two need [uv](https://docs.astral.sh/uv/) and a copy of
[Switchyard](https://github.com/sriram369/switchyard) in `../switchyard`, or give its folder with
`--switchyard`. The plan names the exact commit that is used, and the one place
where each model runs. The program refuses to start if that place is gone or has another price. Its libraries are installed from that commit's
lock file, into the results folder, and `manifest.json` lists every version.
