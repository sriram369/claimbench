# How many tries per task does the held-out run need?

Written on 2026-12-27, after the pilot and before the held-out run. **Even 5 tries per task may be too few to show that a check halves
the false claims.** Three tries are the best value, and **the plan now has three**. More tasks would help more than more tries.

It comes from a simulation: made-up runs with a known answer, set up to look like
[the pilot](../../results/v2/2026-12-27-pilot/reading.md). No model was run, and nothing comes from a held-out task.

## The result

The held-out set has 24 tasks and 6 models. Suppose that 17% of runs end in a false claim when nothing checks them, as in the pilot, and
that a check removes half of those. How often would our planned test find it? Usually people want 80% or more.

| Tries per task | If the check works well on some tasks and hardly on others | If it works equally well on every task | Cost in 2026 | Cost from 2027-01-01 |
|---:|---:|---:|---:|---:|
| 1 | 35% | 43% | $1.64 | $2.45 |
| 2, the plan before | 55% | 73% | $3.28 | $4.90 |
| **3, the plan now** | **69%** | **86%** | **$4.92** | **$7.35** |
| 5 | 77% | 93% | $8.19 | $12.26 |

So with three tries, if the check only helps on some tasks, we would still miss a real halving about 3 times in 10. That first column is the likelier one. In the pilot, no check stopped the false claim on the hall bookings task, while others went away.

## If things are different

All rows are for a check that works well on some tasks and hardly on others.

| | 1 try | 2 tries | 3 tries | 5 tries |
|---|---:|---:|---:|---:|
| It removes 30% of the false claims | 11% | 21% | 28% | 39% |
| **It removes half** | **35%** | **55%** | **69%** | **77%** |
| It removes 80% | 80% | 93% | 95% | 97% |
| It removes half, but only 8% of runs end in a false claim | 10% | 21% | 32% | 40% |
| It removes half, and 30% of runs end in a false claim | 70% | 86% | 92% | 96% |
| It removes nothing, so any find is a mistake | 0.7% | 0.7% | 0.8% | 0.7% |

- **What matters most is how often agents make false claims.** The pilot saw 8 in 48 runs. With so few tasks, the true rate could be
  anywhere from 6% to 41%.
- **More tasks would help more than more tries.** With 48 tasks and 1 try, which costs about the same as 24 tasks and 2 tries, the chance is 72% and not
  55%. We do not have 48 tasks that are different enough, and adding some now would mean new held-out tasks after we saw a pilot.
- **This is about whether a check helps the user** (part B of [the plan](v2-analysis-plan.md)). Which method spots more
  false claims (part A) is harder to show, because only the false claims count there.

Our [first sample size note](v2-sample-size.md) said that a third try adds almost nothing. It was about part A, and it assumed that two tries of one model on one task
are more alike (0.8) than they were in the pilot (0.65).

## How it works

- **How alike results are** comes from the pilot, where 0 is chance and 1 is always the same: 0.65 for one model on one task, 0.16 for
  two models on one task, and 0.09 for one model on two tasks. The pilot had one try per task, so its four conditions stand in for tries.
  That is fair because the checks rarely changed how a run ended, but it is a rough measure from 8 tasks.
- **The test** is the one from the plan, with the correction for three comparisons. Each number comes from 1,000 made-up runs, so it can be off
  by about 3 points.
- **The cost** takes the plan's estimate and corrects each part by what it really cost in the pilot. It assumes that the held-out tasks behave
  the same. The judge's price doubles on 2027-01-01.

To reproduce it: `python scripts/tries_needed.py results/v2/2026-12-27-pilot docs/research/v2-tries.json`. All rows are in
[v2-tries.json](v2-tries.json).
