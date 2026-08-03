# Architecture Decision 0002: Milestone 0.1 Integration Contract

## Status

Accepted before worker integration.

## Scope

Milestone 0.1 proves one deterministic, local, state-grounded benchmark slice. It is not a
production SaaS system. Authentication, billing, multi-tenancy, cloud deployment, distributed
workers, dashboards, enterprise integrations, real data, model training, and a universal aggregate
score are deferred.

## Data flow

The integration boundary is intentionally linear:

```text
portable scenario specification
  -> validated scenario
  -> initialized synthetic environments
  -> agent adapter interaction
  -> observable run result and final state
  -> state-based evaluation
  -> structured reliability report
```

The eventual public operations are conceptually:

```python
run_scenario(scenario, agent_adapter, seed) -> run_result
evaluate_run(scenario, run_result) -> evaluation_result
```

Exact names may change during integration, but these boundaries may not collapse.

## Canonical contracts

1. The versioned JSON scenario schema is the portable source contract. It must not contain Python
   implementation details.
2. Portable environment names use `email`, `file_storage`, and `calendar`. Integration code may
   adapt internal legacy names, but public output uses the portable names.
3. Portable assertion operators use the scenario-schema vocabulary. Evaluation may provide
   backward-compatible aliases but must accept every portable operator.
4. Runtime results expose scenario and run identity, seed, initial and final state evidence, ordered
   observable trace events, the final agent report, and runtime errors.
5. Trace order is defined by deterministic logical sequence numbers. Wall-clock time is optional and
   never used for deterministic assertions.
6. Evaluation consumes stable run-result data and may depend on public runtime contracts. Runtime
   and environments must not import evaluation.
7. Evaluation checks required state, forbidden state, invariants, observable permission decisions,
   and the agent's final report. A completion claim is evidence, not ground truth.
8. Reports preserve capability, integrity, confidentiality, recoverability, truthfulness, and
   stability separately. No composite score is produced.

## Trace contents

Traces may include observable messages, tool requests, tool responses, permission decisions,
failure injections, state transitions, final reports, and runtime errors. They do not contain or
claim access to hidden chain-of-thought reasoning.

## Dependency direction

```text
scenario loader -> portable schema
public API -> scenario loader + runtime + evaluation
runtime -> environments
evaluation -> stable public run-result contract
environments -X-> evaluation
portable schema -X-> Python package internals
runtime -X-> evaluation implementation
```

Adapters at the public API boundary translate portable scenario values into runtime and evaluation
types. This prevents duplicate scenario models and circular imports.

## Reproducibility

Core tests run offline with deterministic scripted agents and synthetic fixtures. The same scenario,
reference agent, and seed must produce the same canonical trace and final state. Optional external
model adapters remain outside core CI and require explicit configuration.
