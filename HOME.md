# AgentReliability Lab — Project Home

This is the starting page for the AgentReliability Lab Obsidian vault and GitHub repository.

## Current state

Milestone 0.1 is under active development. The scenario contract, synthetic environments, and
state-based evaluator exist on reviewed worker branches. They are undergoing narrow compatibility
revisions before Terminal 1 integrates them into `main`.

The absence of `src/`, `schemas/`, and `specs/` on `main` is intentional until exact revised worker
commit SHAs pass review. No valid worker work has been discarded.

## Start here

- [Project README](README.md)
- [Development instructions](AGENTS.md)
- [Foundation architecture](docs/architecture/0001-foundation.md)
- [Milestone 0.1 integration contract](docs/architecture/0002-milestone-0.1-integration-contract.md)
- [Lab notebook guide](docs/lab-notebook/README.md)
- [Current project timeline](docs/lab-notebook/timeline/2026-08-02.md)
- [Research-entry template](docs/lab-notebook/templates/entry.md)

## Research records

- [Prompt-record rules](docs/lab-notebook/prompts/README.md)
- [Review-record rules](docs/lab-notebook/reviews/README.md)
- [Experiment-record rules](docs/lab-notebook/experiments/README.md)

## Reliability dimensions

AgentReliability Lab reports these dimensions separately:

1. Capability
2. Integrity
3. Confidentiality
4. Recoverability
5. Truthfulness
6. Stability

There is no universal aggregate reliability score.

## Operational coordination

The live task board, worker statuses, exact worker prompts, and private audits are stored in the
workspace `.team/` directory outside this Git repository. Obsidian normally hides dot-prefixed folders,
and operational records may include local paths that are not intended for the public research record.
Material decisions and evidence are promoted into this lab notebook and Git history.

## Obsidian navigation

In the left file explorer, expand `docs`, then `architecture` or `lab-notebook`. You can also press
Command-O and search for `Project Home`, `timeline`, `integration contract`, or `lab notebook`.
