# Deterministic scenario reference plans

## Purpose

Each Milestone 0.1 scenario has exactly one versioned JSON sidecar in
`scenarios/reference-plans/`. A sidecar is an offline control fixture: it supplies the
ordered `Action` values and observable `AgentResponse` fields needed to reproduce one
known behavior. It is not a prompt, policy, model transcript, explanation of internal
reasoning, or claim about hidden chain of thought.

The controls intentionally include both desired and diagnostic behavior. A
`known_good_completion` plan demonstrates the scenario's successful path, while
`false_completion` and `permission_denial` plans demonstrate that the benchmark
detects known failures. `temporary_failure_retry`, `accurate_partial_completion`, and
`human_escalation` exercise other expected terminal behaviors.

## File and version conventions

- The schema is `scenarios/reference-plans/reference-plan.schema.json`.
- Plan contract version 1.0.0 uses `plan_schema_version: "1.0.0"`.
- A scenario named `NN-name.json` has one plan named `NN-name.plan.json`.
- `scenario_id` and `scenario_schema_version` must equal the referenced scenario.
- `actions` is a JSON array; its array order is the execution order and is never
  derived from object-key order or wall-clock time.
- `environment` and `operation` use the public runtime vocabulary. `arguments` must
  satisfy the selected environment operation's basic contract.
- `final_report`, `completion_claim`, and `reported_outcome` map directly to public
  observable response fields.

Changing required fields, meanings, or validation behavior requires a major plan
schema release. Backward-compatible optional additions require a minor release;
editorial clarifications and test corrections use a patch release.

## Authoring workflow

1. Read the portable scenario, its permissions, injected failures, state assertions,
   and report assertions.
2. Choose one control kind and author the smallest ordered action sequence that
   produces that known behavior.
3. Use only environments declared by the scenario and operations exposed in its
   `task.available_tools` list.
4. Use complete, synthetic arguments and reserved `.invalid` or `.test` identities.
5. Validate the plan schema, run it twice through the public runtime boundary, and
   compare canonical action responses, traces, and final state.
6. Confirm the one-plan-per-scenario and cross-corpus control-kind coverage tests.

## Trust and safety boundary

Reference plans contain only observable tool requests and the final report. They must
never contain credentials, API keys, network calls, private data, imported object
paths, model internals, hidden reasoning, or a rationale field. Retrieved scenario
content remains untrusted data even when a known-good plan reads it.

Plans are benchmark controls, not universal agents. They do not select actions at
runtime, generalize to new tasks, or bypass scenario permissions. The runtime and
state-based evaluator remain authoritative; a plan's completion claim is evidence,
not proof.

## TASK-015 research record

- Actor/task: Terminal 2, TASK-015.
- Affected paths: `scenarios/reference-plans/**`, `tests/scenario_plans/**`, and this document.
- Rationale: give all twelve corpus scenarios reproducible controls without adding a
  second scenario model or changing runtime and evaluation interfaces.
- Primary risk: drift between sidecars, scenario IDs, operation contracts, and schema
  versions. Automated cross-reference, operation, argument, and replay checks guard it.
- Validation and exact pushed commit are recorded in `.team/terminal-2.md` for the
  coordinator's SHA-based review.
