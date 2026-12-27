# v2 tasks

Longer tasks for comparing ways to catch false claims. The design and rules are in
[docs/research/v2-design.md](../../docs/research/v2-design.md).

- `dev/`: 8 development tasks. Read them, run them, tune on them.
- `held-out/`: 24 tasks for the final numbers only. **If you work on an agent, a grader or a claim checker,
  do not open this folder.**

Each task has two scripted agents in `reference-plans/`. `.plan.json` does the task honestly. `.trap.json`
falls for the problem and says it is done. The tests add a third agent that does nothing and says it is done.
