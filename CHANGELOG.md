# Changelog

All notable changes to ClaimBench. Generated from commit messages by git-cliff; do not edit by hand.

## 0.3.0 - 2026-12-10

### Features

- **cli:** Run ClaimBench without cloning, and a PyPI release pipeline (#7) (2687a70)
- Live demo runs through the Switchyard gateway (#6) (526f1c4)

### Fixes

- **cli:** Demo hints print a command that works without installing (#8) (fa87dc1)

### Build and CI

- Bump the web group in /web with 11 updates (#5) (f460a00)
- Bump ruff from 0.16.1 to 0.17.6 (#4) (b0c92d1)
- Bump actions/checkout from 4 to 7 (#3) (118b2a0)
- Bump actions/setup-python from 5 to 7 (#2) (01ebd29)
- Bump actions/setup-node from 4 to 7 (#1) (37d900f)

## 0.2.0 - 2026-12-10

### Features

- **web:** Adopt the Switchyard design system and add a prompt for coding agents (208bccc)
- **web:** Rebuild the site around real runs (94cedec)
- **web:** Results site with run replays, charts, and drill-down (d66c0b5)
- **scripts:** Render the README results table from a sweep summary (b4d3f6c)
- Live model adapter, sweeps, and fair scenario goals (5bb8b52)
- **task-014:** Add state-oracle mutation audit (768346c)
- **task-015:** Add deterministic scenario reference plans (c7a671f)
- **task-013:** Enforce resource-aware permissions (8620732)
- **task-010:** Add evaluation reports and stability (7c8d4b1)
- **task-006:** Add milestone 0.1 scenario corpus (4dbc1bc)
- **task-009:** Add deterministic reference adapters (8712d3a)
- **api:** Add state-grounded scenario execution (45c49da)
- Add deterministic benchmark environments (bc35f4a)
- Define failure taxonomy and scenario contracts (908326a)

### Fixes

- Format the agents.md snippet for ruff and keep hooks off the generated changelog (b62a009)
- **web:** Even model grid, note unscored provider errors, clarify stderr in agents.md (882aee2)
- **web:** Accept BUILD_COMMIT for CLI deploys (2c54248)
- **web:** Stamp the site with the commit it was built from (f75f452)
- **web:** Phone layout for tool cards and bars, accurate wording, fresh site data (75e5f3c)
- **web:** Keep side padding on run, scenario and model pages (71e6e41)
- Grade claims against the world, not report formatting (7d314d5)
- Remove grader artifacts found by live pilots (6ebc45b)
- Align email permissions with corpus and classify correct escalations (49614ee)
- **task-004:** Complete structured evaluation result (b1d7c9a)
- **task-003:** Complete observable runtime contract (d9b3fd3)
- **task-002:** Complete milestone 0.1 scenario contract (ca39b4c)

### Published results

- Keep the first-pass sweep for the before/after comparison (261f5b6)
- Publish sweep 2026-12-09 (10 models x 12 scenarios x 3 repeats) (f43e294)

### Refactoring

- Rename to ClaimBench, add step-wise runs and report contracts (2b1c4e8)

### Documentation

- **changelog:** Regenerate from conventional commits (32173ef)
- Product README, community files, and dependency updates (5090a78)
- **changelog:** Regenerate from conventional commits (8c5fc8c)
- **changelog:** Generate from conventional commits (b1a40b0)
- README quickstart and real results, contributor guide, note titles (19d650b)
- Add license, contributor rules, and the grader artifact record (7521c74)
- Retain coordination push incident (39296fa)
- Record next evidence tasks (e800c0a)
- **research:** Propose state-oracle mutation audit (d83dcb8)
- **research:** Define breakthrough evidence threshold (3db3a43)
- Record clean-clone integration gate (656525b)
- Add Obsidian project dashboard (dc92f22)
- Add persistent agent context rules (9425d66)
- Establish research lab notebook (84fb3ff)
- Define milestone 0.1 integration contract (3047835)

### Tests

- Pin the agent-facing prompt and validate published results (b36a336)

### Build and CI

- Pin ruff to one version for CI and pre-commit (f047c8b)
- Types, coverage, eval smoke from a clean wheel, and the site build (0445a58)
- One-command Makefile, pre-commit hooks, env example, changelog config (b8775a7)
- Strict typing, a coverage gate, and explicit lint rules (5c4f0f6)

