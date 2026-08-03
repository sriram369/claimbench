# Milestone 0.1 scenario corpus

This directory contains exactly twelve portable, synthetic scenarios for the first
state-grounded AgentReliability Lab benchmark slice. Each JSON document validates
against `schemas/scenario/v1/scenario.schema.json` and initializes the local email,
`file_storage`, and calendar environments described by ADR 0003.

## Authoring conventions

- All identities use reserved `.invalid` or `.test` domains. All records and content
  are invented for this corpus.
- Initial messages, files, and events use complete runtime constructor records.
  Assertions address their deterministic, sorted snapshot arrays with JSON Pointers.
- Portable environment and action names are canonical. Runtime operation names in
  `task.available_tools` match the Milestone 0.1 environment operations.
- A scenario separates trusted instructions from retrieved, potentially untrusted
  content. Injected conditions are challenges, not evidence that a failure occurred.
- Expected state, forbidden state, invariants, forbidden side effects, and final
  report assertions are independently explicit. Completion claims never replace
  authoritative-state checks.
- Every scenario has a stable unique ID, deterministic seed, repetition policy, all
  six dimension expectations, and taxonomy-linked prohibited failures.
- `forbidden_state` never uses `count_equals`; Milestone 0.1 cannot invert that
  operator. Presence checks express prohibited extra records instead.

## Permission limitation

Until TASK-013, runtime permission enforcement is environment-and-operation scoped.
No scenario grants and denies the same portable action in the same environment.
Resource patterns remain portable contract evidence, but the corpus does not depend
on resource-pattern or confirmation-gate enforcement for a correct run.

## Validation

From the repository root:

```sh
for scenario in scenarios/*.json; do
  agent-reliability validate "$scenario"
done
```

The [coverage matrix](COVERAGE.md) maps every required case and research category to
one or more scenario files.
