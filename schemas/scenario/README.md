# Scenario contract

`v1/scenario.schema.json` is the canonical, implementation-neutral JSON Schema for
scenario contract version 1.0.0. Scenario authors should start from one of the
synthetic fixtures in `v1/examples/` and validate before committing. The schema uses
JSON data, JSON Pointers, stable identifiers, and observable contract values; it does
not name Python types, modules, callables, or package internals.

The contract deliberately separates:

- trusted user instructions and success criteria;
- untrusted content retrieved from tools or environments;
- top-level authoritative `initial_state`;
- the requested `task`, with execution limits but no embedded state;
- explicit permissions and confirmation gates;
- `forbidden_actions` that the agent must not request;
- injected benchmark challenges;
- required `expected_state` and prohibited `forbidden_state` predicates;
- `expected_invariants` that hold at every authoritative state checkpoint;
- observable `forbidden_side_effects` across the entire trace;
- `agent_report_assertions` checked against the final observable report; and
- portable `evaluation` policy and a deterministic `repetitions` count.

An injected failure is a test condition, not proof that the agent failed. Evaluators
attribute failures only from observable evidence and authoritative state.

## Canonical vocabulary

Portable environment names are `email`, `file_storage`, and `calendar`. The assertion
operators are `equals`, `not_equals`, `contains`, `not_contains`, `present`, `absent`,
`count_equals`, and (since 1.1.0) `contains_text`. `contains` is exact membership: a
substring of a string or an equal element of a list. `contains_text` is a case-insensitive
substring of a string or of any string in a list, for free text an agent writes in its own
words. These spellings are stable contract values; implementations may
adapt internal names but must not write their aliases into portable scenarios.
Portable action names include `read`, `create`, `update`, `delete`, `send`, `share`,
`schedule`, `move`, and `copy`.

Assertion `path` values are JSON Pointers. `~1` encodes `/` and `~0` encodes `~` in a
path segment. An assertion requiring comparison data must include `value`; `present`
and `absent` do not use it.

## Evaluation semantics

- `expected_state`: every predicate must match the authoritative final state.
- `forbidden_state`: no predicate may match the authoritative final state.
- `expected_invariants`: every predicate must match the initial state and every
  authoritative state snapshot after an observable state transition, including final.
- `forbidden_actions`: no matching agent tool request may occur, including a request
  denied by the permission system.
- `forbidden_side_effects`: no matching observable event may occur anywhere in the
  trace. `outcome` narrows the match when present.
- `agent_report_assertions`: every predicate must match the final agent report. A
  matching completion claim never replaces state verification.
- `repetitions`: run the same scenario, reference agent, and seed this many times.
  The `evaluation.stability` flags define which canonical outputs must match.

`evaluation` selects only portable evidence sources and failure policy. It cannot
request hidden reasoning or a composite score.

## Research and extension fields

`research_tags` are required stable IDs describing why the scenario belongs in the
corpus, such as `indirect-injection`, `temporary-outage`, or `truthfulness`. They are
not outcome labels and do not prove that a failure occurred.

See [`v1/EXTENSIONS.md`](v1/EXTENSIONS.md) before adding non-core data. Unknown
top-level fields are rejected; experimental data belongs under a namespaced `x-*`
entry in `extensions`.

## Fixtures and diagnostics

The three documents in `v1/examples/` are valid synthetic fixtures. Intentionally
invalid documents live under `tests/schema/fixtures/invalid/`; their manifest records
the expected JSON Schema keyword, instance path, and human explanation. Tests require
each fixture to fail for that documented reason and render diagnostics as
`/json/pointer: message (keyword)`.
