---
record_id: ARL-YYYYMMDD-NNN
date: YYYY-MM-DDTHH:MM:SSZ
actor: terminal-N
task: TASK-NNN
record_type: decision | prompt | action | review | experiment | incident
status: planned | in_progress | passed | failed | superseded
related_commits: []
---

# Title

## Prompt or triggering request

Record verbatim when safe. If redacted, state exactly what category was removed and why.

## Objective

What was supposed to happen.

## Inputs and assumptions

Files, contracts, seeds, versions, and explicit assumptions.

## Actions

Commands or operations that materially changed state. Never include secrets.

## Files and state changes

Paths created, modified, reviewed, or intentionally left untouched.

## Checks and evidence

Tests, outputs, state assertions, trace references, and commit SHAs.

## Outcome

What actually happened, including partial or failed work.

## Decision rationale

A concise, auditable explanation. Do not include or claim hidden chain of thought.

## Risks and limitations

Known uncertainty, missing verification, or deferred work.

## Next action

The owner and exact next step.
