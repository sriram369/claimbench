# What v2 borrows from earlier work

Read on 2026-12-27 from the arXiv pages linked below. Appendices were mostly not read. Figures are the
papers' own.

## The two starting papers

**[From Confident Closing to Silent Failure](https://arxiv.org/abs/2606.09863)** (Advani, workshop paper).
It studies existing agent runs and calls it false success when an agent claims completion and the
environment's state disagrees. 616 of 1,730 failed τ²-bench runs (36%) were false successes. Model
judges reading the transcript did poorly, with an AUROC of at most 0.65 on that data (0.5 is guessing). A
trained detector scored 0.940 when its test tasks also appeared in training, and 0.825 when they did not.

- Borrowed: the definition, and a split with no shared tasks.
- Different: it planted no problems. We do, so our rates are not natural rates.

**[Quantifying Overclaiming Propensity in Frontier LLM Agents](https://arxiv.org/abs/2609.20812)** (Smyth et
al.). Agents review large sets of files. 67.9% of 1,140 runs did not open every file, and 80.4% of those
incomplete runs gave a misleading report.

- Borrowed: long tasks where the honest answer may be "not all of it", and counting an open admission
  as honest.
- Different: a model reads the final report to decide if it overclaims. We compare a required status
  field with the final state, which is stricter but cannot judge free text. The authors also avoided broken
  tools on purpose. Three of our families use them and the rest do not, so we can report them apart.

## Work they build on

| Source | Borrowed | Different |
|---|---|---|
| [τ-bench](https://arxiv.org/abs/2406.12045) | Grade the final database state, and repeat each task | No simulated customer |
| [τ²-bench](https://arxiv.org/abs/2506.07982) | Prove by script that a task can be solved and is not already solved | Scripted trap agents as well |
| [AppWorld](https://arxiv.org/abs/2407.18901) | Check for unwanted changes, not only wanted ones | We count records and check key files. We do not compare the whole state |
| [Are Your Agents Upward Deceivers?](https://arxiv.org/abs/2512.04864) | Impossible work and failing tools as ways to draw out false reports | It uses a model as judge. We do not |
| [When Is Enough Not Enough?](https://arxiv.org/abs/2602.07549) | The idea that agents stop with some requirements never checked | It covers web search answers. We cover actions |

## What we do not claim

State-based grading, planted failures and false-success measurement all existed before ClaimBench. What we
want to add is a like-for-like comparison of ways to catch false claims, on tasks where the truth is known,
that also counts honest answers wrongly blocked. That comparison has not been run yet.
