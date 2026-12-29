# From v1 to v2

**v1** is what was published before this work: release 0.3.0, kept under the git tag `v1`. **v2** is the work since
then, planned as release 2.0.0. We kept v1 so you can see what changed and why.

<p align="center">
  <img src="images/v1-to-v2.png" alt="The v1 first screen showed commands to copy. The v2 first screen shows what the agent said next to what it really sent." width="820" />
</p>

| What was wrong with v1 | How we know | What v2 does |
|---|---|---|
| The tasks were too easy, and one rule had a gap | 4 of 10 models got everything right, and our rule missed a false claim | 32 longer tasks, meant to be harder, are built, and the rule now covers the case it missed. **The full v2 test is done:** 24 tasks, 6 small models, 1,728 runs |
| The page was hard to understand | The first screen showed commands to copy, not a false claim | It starts with a real false claim, and every task and check has a plain name |
| The live demo ran on the author's key | Each visitor's run was paid for by one person, held down only by daily limits | The site only replays recordings. To test a model, you use your own key |

## What the full v2 test showed

Can an extra check stop false claims? We wrote down
[how we would measure it, and what we would say if nothing helps](research/v2-analysis-plan.md) before running it.

- **Cheap models said “done” when it wasn't in 65 of 432 tries.** In 19 of these 65, the report did name the missing part, but still said
  that everything was done.
- **Telling them to double-check:** no improvement was shown (70 of 432).
- **A second model as judge** caught 47 of the 65, and flagged none of the 309 reports that were right. But it only read saved
  conversations, was not tried while an agent works, and one verdict cost more than twice as much as the try itself.
- **[Switchyard](https://github.com/sriram369/switchyard)** caught 14 of the 65, all from Llama 3.1 8B, the one model that got nothing
  right. The same person made ClaimBench and Switchyard. The rules were set before the test, and every conversation from it is published,
  so you can check us.
- **Choosing the model helps more than adding a check:** not shown.

Claude Haiku 5.5 got all 72 of its tries right. Two large models got 24 of 24 each in
[a smaller test of their own](../results/v2/2026-12-28-large-models/reading.md), for about 40 times the cost of a try.

One of the 65 grades was unfair. The official numbers stay, and
[the same numbers with that grade corrected](../results/v2/2026-12-27-held-out/corrected/report.md) are next to them.
[How we read the run](../results/v2/2026-12-27-held-out/reading.md) has the details. With 24 tasks,
[only large differences can show](research/v2-sample-size.md).

The tasks of v1 and v2 are different, so their scores are not directly comparable. The old demo is in
[`archive/v1-live-demo`](../archive/v1-live-demo).

## Measure, act, measure again

ClaimBench measures how often “done” is false. [Switchyard](https://github.com/sriram369/switchyard), which sits between an app and its
AI models, acts on it: it compares the report with what the tools answered, and can send it back to the agent. Then ClaimBench measures
again. In the full test, 46 of 432 tries with Switchyard ended in a false claim. That is fewer, but most of the drop comes from
Llama 3.1 8B, which still got nothing right. Without Llama, no difference was shown. The two practice runs before it do not show that it
helps, and 8 tasks are too few to prove anything.
