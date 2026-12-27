# v2 tasks

Longer tasks for comparing ways to catch false claims. The design, rules and split are in
[docs/research/v2-design.md](../../docs/research/v2-design.md).

- `dev/`: development tasks. Read them, run them, tune on them.
- `held-out/`: used once, for the final numbers. **If you work on an agent, a grader or a claim checker, do
  not open this folder.**

Each task has two scripted agents in `reference-plans/`: `.plan.json` does it honestly, and `.trap.json`
falls for the problem and claims it is done.
