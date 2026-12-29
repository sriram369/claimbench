# How many held-out tasks do we need?

**Changed on 2026-12-27, after the pilot:** the held-out run now has 3 tries per task. [Why](v2-tries.md). The rest of this note is as it was.

We chose **24 held-out tasks, 2 tries each**. This note shows why, and what a run of that size cannot show.
It comes from a simulation: made-up results with a known answer. No model was run.

## The question

We want to compare ways to catch false claims, such as asking the agent to double-check or asking a second
model. If one method catches 60% and another 70%, would our test notice? Or could luck explain the gap?

The answer depends on two things:

- **How often agents make false claims.** A method can only catch what happens. We tried 5%, 15% and 30% of
  tries. For comparison, v1 had 12 false claims in 357 tries, about 3%.
- **How alike the results are.** A model that gets a task wrong once usually gets it wrong again, so a second
  try adds little. In v1, the correlation between two tries of one model on one task was 0.85, where 1 means
  always the same.

## The result

The table shows the smallest gap between two methods that the test would find 80% of the time, in percentage
points. Smaller is better. "Cannot" means that even a gap of 100 points could be missed. Every row uses 5
models and 2 tries.

| Held-out tasks | Caught, 5% false | False alarms, 5% | Caught, 15% false | False alarms, 15% | Caught, 30% false | False alarms, 30% |
|---:|---:|---:|---:|---:|---:|---:|
| 8 | cannot | 35 | cannot | 39 | 78 | 36 |
| 16 | cannot | 21 | 66 | 22 | 53 | 24 |
| 24 | 94 | 16 | 55 | 17 | 43 | 18 |
| 32 | 77 | 15 | 44 | 15 | 38 | 15 |
| 48 | 60 | 12 | 37 | 12 | 31 | 12 |

"Caught" is the share of false claims a method stops. "False alarms" is the share of honest reports it
blocks by mistake.

More tries per task help much less than more tasks. With 24 tasks and 15% false claims:

| Tries per task | 1 | 2 | 3 | 5 |
|---|---:|---:|---:|---:|
| Smallest gap found, caught | 65 | 55 | 54 | 48 |
| Smallest gap found, false alarms | 19 | 17 | 16 | 16 |

## What this means

1. **Only large differences will show.** At 15% false claims, two methods must differ by about
   55 points in what they catch. We will not be able to rank methods that are close.
2. **False alarms are easier to compare**, because most reports are honest. A gap of about
   17 points would show.
3. **If agents rarely make false claims here, the catch rate comparison will say nothing.** We will publish
   that result too.
4. **Why 24 and not more.** Going from 24 to 32 tasks would find gaps 5 to 17 points smaller, depending on how
   often agents make false claims. But a new task has to differ in structure as well as in names, and we were
   running out of new structures. Near-copies would look like more evidence without being more.
5. **Why 2 tries.** The second try shows whether a model is steady. A third adds almost nothing.

## If our assumptions are wrong

Same plan (24 tasks, 2 tries, 15% false claims), changing one thing at a time. The starting point is
55 for caught and 17 for false alarms.

| Change | Caught | False alarms |
|---|---:|---:|
| 3 models instead of 5 | 67 | 20 |
| 8 models instead of 5 | 47 | 18 |
| Results less alike (0.5) | 48 | 15 |
| Results more alike (0.9) | 60 | 20 |
| Every method judges the same tries | 55 | 17 |

## A warning for the real analysis

We also checked the statistical test itself, by simulating methods with a known gap.

| True gap in caught, points | How often the test finds a gap |
|---:|---:|
| 0 | 4.5% |
| 20 | 21% |
| 30 | 37% |
| 40 | 65% |

With no real gap, the test should find one in about 1.7% of cases. It found one in
4.5%. It is a little too eager, so the table above is slightly optimistic. The
comparison must use a test that passes this check, and the same simulation can prove it.

It now does. [The analysis plan](v2-analysis-plan.md) uses a different test, with 6 models, and shows how
often it finds a real gap.

## Assumptions

- 5 models, and 3 methods compared two at a time. The usual 5% chance of a false find is shared over the three
  pairs.
- A method catches 60% of false claims and blocks 10% of honest reports on average.
- Likeness is 0.8 on a scale from 0 to 1. For false claims, 40% of it comes from the task and 60% from the
  model on that task. For the methods, 25% comes from the task, 50% from the method on that task and 25% from
  the model on that task. These shares are our guesses. v1 had too few false claims to measure them.
- Each method gets its own runs. Uncertainty is computed across tasks, not across tries.
- 400 simulated runs per row, so figures can move by a few points.

To reproduce it: `python scripts/simulate_held_out.py docs/research/v2-sample-size.json`. All rows, including
other numbers of tries, are in [v2-sample-size.json](v2-sample-size.json).
