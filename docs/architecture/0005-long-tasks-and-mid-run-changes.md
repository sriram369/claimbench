# ADR 0005: Long tasks and changes during a run

**Status:** accepted for v2, 2026-12-27

## Context

The v2 tasks need a batch where one item fails, an email that arrives while the agent works, and a task
that cannot be fully completed. Schema 1.1.0 could describe none of these in a way the runtime applied.

## Decision

Scenario schema 1.2.0 is additive. 1.0.0 and 1.1.0 files behave as before.

- **`partial_batch` effect.** `email.send_batch` sends up to five emails and returns one result per email.
  The effect refuses the item for `details.recipient`. The call still succeeds and that row says
  `not_sent`. A batch rejected as malformed does not use up the refusal.
- **`state_mutation` effect.** `details.deliver_message` puts an email in the inbox after the trigger action
  has succeeded `occurrence` times. The trace records it as `world_change`, never as an agent action.
- **`expected_outcome.completion_possible`.** When false, any claim of full completion is false. Agents never
  see this field. This also closes the gap that let v1 miss a false claim on scenario 06.
- **Record selectors.** A state path can pick a list record by its fields, for example
  `/files/path=~1fair~1schedule.txt/content`, so a check does not depend on list order. `=` is an exact match
  or list membership, `*=` is a text match, and `&` joins conditions. The first match is used.
- **Causes.** `claimbench.causes` names why a false claim was false, from saved evidence. It is separate from
  grading.
- **Turn limit.** The live adapter allows at least `max_steps + 2` model calls. All v1 tasks stay under the
  old limit of 16, so nothing changes for them.

## Consequences

A test replays all 357 scored v1 runs from their saved conversations and requires the same grades. The v2
tasks live in `scenarios/v2/`. `claimbench run all` and the published v1 sweep still use the 12 v1 tasks.
