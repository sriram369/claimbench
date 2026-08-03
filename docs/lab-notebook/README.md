# AgentReliability Lab Notebook

This directory is the durable, Git-versioned research record for AgentReliability Lab. The files are
standard Markdown and may be opened directly as an Obsidian vault without making Obsidian the source
of truth.

## What we record

- Product and research decisions, including rejected alternatives
- Milestone requirements and changes in scope
- Reproducible experiment prompts that are safe to publish
- Scenario and benchmark design decisions
- Reviewed commit SHAs and integration evidence
- Commands that materially change project state
- Test, validation, build, and reproduction results
- Failures, corrections, limitations, and unresolved questions
- Evidence supporting paper claims

We do not record credentials, tokens, private data, Nouveau material, hidden model chain of thought, or
claims that hidden reasoning was observed. A concise decision rationale is recorded instead.

## Directory structure

- `timeline/`: chronological project history
- `prompts/`: publishable experiment and agent prompts
- `reviews/`: commit and milestone review records
- `experiments/`: reproducible experimental runs and results
- `templates/`: required note formats

Architecture decisions remain in `docs/architecture/`. Operational coordination, exact worker
handoffs, and private local instructions remain in the workspace `.team/` directory.

## Recording rule

Every material change must identify the actor, task, affected files, command or operation, result,
tests, related commit SHA, decision rationale, and next action. Corrections append history; they do not
silently rewrite an earlier result.

## Using Obsidian

Open the repository root as an Obsidian vault. The `.obsidian/` directory is ignored so personal UI
settings do not pollute the research history. GitHub and ordinary Markdown tools remain fully usable.
