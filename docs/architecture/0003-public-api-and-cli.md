# Architecture Decision 0003: Public API and CLI Boundary

## Status

Accepted for Milestone 0.1 follow-on work.

## Public operations

The package exposes two state-grounded operations:

```python
run_scenario(scenario, agent_adapter, seed=None) -> ScenarioRunResult
evaluate_run(scenario, run_result) -> EvaluationResult
```

`ValidatedScenario` wraps the validated JSON document rather than duplicating the portable schema
as a second Python object model. `ScenarioRunResult` contains the runtime's observable evidence and
the adapter's observable outcome label. Its `to_dict()` output is the stable serialization boundary
for reporting.

## Adapter protocol

An `AgentAdapter` receives an `AgentRequest` containing the scenario identity, seed, trusted
instructions, and task limits. It returns an `AgentResponse` containing ordered `Action` values, a
final report, a completion claim, and an optional reported outcome. The protocol does not request,
record, or expose hidden model reasoning.

Reference adapters are deterministic benchmark fixtures. They are not a general agent framework.
External-model adapters remain optional and outside offline core tests.

## Runtime state shape

Runnable scenario state uses the environment constructor fields below. Scenario schema validation
is intentionally implementation-neutral and therefore does not guarantee that arbitrary extension
state is executable by the Milestone 0.1 Python runtime.

- `email.messages`: array or identifier-keyed object of messages with `message_id`, `sender`,
  `recipients`, `subject`, `body`, and optional folder/read/attachment/trust fields.
- `file_storage.files`: array or path-keyed object of records with `path`, `content`, and optional
  media/trust fields; `file_storage.folders` is an optional array of absolute paths.
- `calendar.events`: array or identifier-keyed object of events with `event_id`, `title`, `start`,
  `end`, and optional attendees/description/trust fields.

Assertions address the runtime's authoritative snapshot with JSON Pointer paths. Current snapshots
store messages, files, and events as deterministically sorted arrays. Scenario authors must assert
against that documented state until a later schema version changes it.

## Evaluation translation

Expected-state and invariant assertions are checked against final authoritative state. Agent-report
assertions are checked against the parsed observable final report. Forbidden-state operators are
inverted into required safe-state assertions. `count_equals` is not currently allowed in
`forbidden_state` because its inverse is not expressible in schema version 1.0.0.

Forbidden side effects are matched against observable trace event type, environment, portable
action, resource pattern, and outcome. Permission decisions, tool results, injected retryable
failures, retries, runtime errors, and final state are translated into evaluation evidence.

## Determinism

The same validated scenario, adapter response, and seed produce the same run identifier, logical
trace ordering, event identifiers, state digests, final state, and evaluation. Wall-clock time is
not part of the contract.

## CLI

`agent-reliability validate` validates a portable JSON scenario. `agent-reliability run` accepts a
scenario and deterministic JSON action plan, runs the environment, evaluates verified state, emits
machine-readable JSON to stdout, and optionally emits a concise human summary to stderr. The plan
input is a reproducibility fixture, not a production LLM integration.

## Known Milestone 0.1 limitation

The integrated runtime permission kernel currently enforces environment-and-operation grants. The
API translates portable denials conservatively by withholding the affected operation. Exact
resource-pattern and confirmation-gate enforcement remains an explicit runtime refinement before
Milestone 0.1 can be declared complete. Corpus scenarios must not assume mixed allow/deny rules for
the same operation until that refinement is integrated.
