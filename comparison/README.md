# The v2 comparison

Can an extra check stop AI agents from saying "done" when they are not? These files say exactly what will be
run. **No real model has been run yet.**

| File | What it is |
|---|---|
| [`pilot.json`](pilot.json) | Stage 1: a small run on the development tasks |
| [`second-pilot.json`](second-pilot.json) | Stage 3: the Switchyard parts again, if Switchyard changed after the pilot. Its commit is updated first |
| [`held-out.json`](held-out.json) | Stage 5: the real comparison, on tasks we never tuned on |
| [`larger-models.json`](larger-models.json) | **Not planned.** Two larger models with no check. Kept in case we want it later |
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
`--switchyard`. The plan names the exact commit that is used. Its libraries are installed from that commit's
lock file, into the results folder, and `manifest.json` lists every version.
