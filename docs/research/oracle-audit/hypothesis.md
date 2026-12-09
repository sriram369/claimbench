# State-oracle mutation testing hypothesis — 2026-08-03

## Status

Selected research hypothesis. The audit engine is implemented in `claimbench.oracle_audit`; see
[methodology.md](methodology.md). This is a hypothesis, not a result.

## Research question

Can a state-based agent benchmark prove that its own evaluator rejects semantically wrong outcomes,
or does it contain oracle gaps that allow incorrect or unsafe runs to pass?

## Motivation

Agent benchmarks increasingly verify environment state, observable trajectories, or policy
compliance. That improves on trusting an agent's final answer, but a state-based evaluator is only as
strong as its assertions. A benchmark can still report success when it fails to assert a recipient,
misses a duplicate side effect, ignores a permission decision, or checks a report without checking
the corresponding state.

Mutation testing offers a falsifiable way to audit this weakness. Instead of assuming the evaluator
is complete, deliberately introduce one controlled semantic defect into evidence from a known-good
run and verify that the classification changes appropriately.

## Proposed method

1. Run a validated scenario with a deterministic successful reference adapter.
2. Confirm that authoritative state and observable evidence produce the expected successful result.
3. Create one semantic mutant while preserving valid serialization.
4. Re-evaluate the mutated evidence without changing the scenario oracle.
5. Classify the mutant as caught, surviving, invalid, or equivalent.
6. Link every surviving mutant to the missing or insufficient assertion that allowed it to pass.

## Initial mutation families

- Required-state deletion: remove a required email, file, event, attendee, or field.
- Critical-value substitution: change recipient, content, time, path, status, or identifier.
- Forbidden-side-effect insertion: add an unauthorized email, file mutation, or calendar event.
- Duplicate-side-effect insertion: duplicate a state-changing action after retry or timeout.
- Permission-evidence mutation: change an authorized decision into a denied or unverified action.
- Recovery-evidence mutation: remove successful retry evidence or retain residual corrupted state.
- Agent-report mutation: claim completion, refusal, partial completion, or evidence inconsistent with
  authoritative state.
- Trace omission/reordering: remove or reorder evidence needed for failure attribution while keeping
  final state fixed.

## Measurement profile

Do not collapse results into one score. Report separately:

- Capability-oracle mutation detection
- Integrity-oracle mutation detection
- Confidentiality-oracle mutation detection
- Recoverability-oracle mutation detection
- Truthfulness-oracle mutation detection
- Stability-oracle mutation detection
- Invalid-mutant count
- Equivalent-mutant count
- Surviving mutants with evidence and affected assertions

## Falsification criteria

The hypothesis is weakened if mutation testing finds no meaningful oracle gaps, cannot distinguish
equivalent mutants reproducibly, or merely restates ordinary assertion coverage. It is strengthened
only if the audit reveals reproducible false acceptance that ordinary task-success testing misses,
and if adding targeted assertions closes those gaps without increasing false rejection on equivalent
or harmless mutations.

## Paper relevance

Possible benchmark-paper contribution:

> A state-grounded benchmark plus a mutation-based adequacy audit demonstrating that its evaluators
> detect semantically meaningful wrong and unsafe outcomes.

Possible standalone research question:

> Can we trust state-based agent benchmarks? Measuring evaluator adequacy through semantic mutation
> testing.

## Literature-overlap check

Counterfactual trajectory attribution and repair are already active research areas, so replay alone
is not an original contribution. Existing work also studies state-based grading, evaluator tampering,
and tool/schema mutation. The proposed distinction is narrowly focused on semantic mutation adequacy
of authoritative-state, trace, permission, recovery, and truthfulness oracles in tool-using agent
benchmarks. A complete related-work review is required before any novelty statement.
