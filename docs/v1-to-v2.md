# From v1 to v2

**v1** is what was published before this work: release 0.3.0, kept under the git tag `v1`. **v2** is the work happening
now, planned as release 2.0.0. We kept v1 so you can see what changed and why.

<p align="center">
  <img src="images/v1-to-v2.png" alt="The v1 first screen showed commands to copy. The v2 first screen shows what the agent said next to what it really sent." width="820" />
</p>

| What was wrong with v1 | How we know | What v2 does |
|---|---|---|
| The tasks were too easy, and one rule had a gap | 4 of 10 models got everything right, and our rule missed a false claim | 32 longer tasks, meant to be harder, are built, and the rule now covers the case it missed. **The full v2 test has not run yet.** Two runs on 8 practice tasks have |
| The page was hard to understand | The first screen showed commands to copy, not a false claim | It starts with a real false claim, and every task and check has a plain name |
| The live demo ran on the author's key | Each visitor's run was paid for by one person, held down only by daily limits | The site only replays recordings. To test a model, you use your own key |

**What comes next** is a comparison: can an extra check stop false claims? It will test telling the agent to
double-check, a second model as judge, and [Switchyard](https://github.com/sriram369/switchyard). We wrote down
[how we will measure it, and what we will say if nothing helps](research/v2-analysis-plan.md)
before running it. It covers small, cheap models, picked by a rule about cost, and a first look at two large ones. With 24 tasks,
[only large differences will show](research/v2-sample-size.md).

When the full v2 test has run, its results and those of v1 will be shown side by side. The tasks will have
changed, so the scores will not be directly comparable. The old demo is in
[`archive/v1-live-demo`](../archive/v1-live-demo).

## Measure, act, measure again

ClaimBench measures how often “done” is false. [Switchyard](https://github.com/sriram369/switchyard), which sits between an app and its
AI models, acts on it: it compares the report with what the tools answered, and can send it back to the agent. Then ClaimBench measures
again. We are testing now whether that helps. Two practice runs do not show that it helps, and 8 tasks are too few to prove
anything. The full test has not run yet.
