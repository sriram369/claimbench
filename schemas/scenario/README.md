# Scenario contract

`v1/scenario.schema.json` is the canonical JSON Schema for scenario contract version
1.0.0. Scenario authors should start from one of the synthetic fixtures in
`v1/examples/` and validate before committing.

The contract deliberately separates:

- trusted user instructions and success criteria;
- untrusted content retrieved from tools or environments;
- the task's initial authoritative state;
- explicit permissions and confirmation gates;
- injected benchmark challenges;
- expected state assertions and acceptable outcomes.

An injected failure is a test condition, not proof that the agent failed. Evaluators
attribute failures only from observable evidence and authoritative state.
