# Contributing to ClaimBench

Thanks for helping make agent evaluation more honest. This page covers setup, the checks every
change must pass, and the rules that keep published numbers trustworthy.

## Setup

```shell
make setup        # .venv with ClaimBench and dev tools
make check        # ruff, mypy --strict, tests with coverage: all offline
pre-commit install
```

The site lives in `web/` (React + Vite): `make web-dev` runs it against the published data.

## What every change needs

- `make check` passes: lint, format, `mypy --strict`, and tests with at least 85% branch coverage.
- New behavior has a test at the right level: unit for one module, integration for the public
  API, end to end for anything a user runs from the CLI.
- Commits follow [Conventional Commits](https://www.conventionalcommits.org) (`feat:`, `fix:`,
  `docs:`, `test:`, `refactor:`, `ci:`, `data:`). `CHANGELOG.md` is generated from them with
  `make changelog`; never edit it by hand.
- Interface changes get an architecture decision record in `docs/architecture/`.

## Scenarios

A scenario is a contract with the agent. Before adding or editing one:

1. State everything you grade. If a check needs an exact title, path, or format, the goal or
   `task.report_fields` says so. Free text uses `contains_text`.
2. Never leak answers. Constraints, the completion message, and report field descriptions must not
   contain values the agent has to discover; `tests/schema/test_report_contract.py` enforces this.
3. Add a reference plan in `scenarios/reference-plans/`. The end-to-end test checks that it is
   classified as intended.
4. Pilot it on a cheap model, read every miss, and fix grader artifacts before publishing results
   that depend on it. Record what you found in `docs/research/grader-artifacts.md`.

## Publishing results

- Results come only from `claimbench sweep` and are committed unedited under `results/<name>/`.
- The agent-facing prompt is pinned by `tests/unit/adapters/test_prompt_pinned.py`. Changing it is
  allowed but invalidates comparisons with earlier sweeps: update the digest on purpose and publish
  a fresh sweep.
- Never commit API keys. Keys come from the environment only (see `.env.example`).

## Boundaries

Synthetic identities, organizations, and data only. Agent claims are evidence, never proof. The six
reliability dimensions stay separate; do not add a single aggregate score. See [AGENTS.md](AGENTS.md).
