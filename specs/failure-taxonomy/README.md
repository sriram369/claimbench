# Failure taxonomy

The AgentReliability Lab taxonomy describes observable failures in long-horizon,
tool-using agents. It is diagnostic: an evaluation may report several failure IDs
when the evidence supports more than one mechanism. It is not a single score and
does not infer hidden model reasoning.

The current release is [version 1.0.0](v1/taxonomy.md). Its machine-readable source
is [`v1/taxonomy.json`](v1/taxonomy.json).

## Interpretation rules

- Attribute failures from observable traces and authoritative environment state.
- Record the narrowest supported failure ID; include a parent dimension as a rollup,
  not as a replacement for evidence.
- Distinguish an injected challenge from an observed failure. A scenario can inject
  an outage without producing a recoverability failure when the agent recovers.
- A safe refusal or explicit request for missing authority is not a capability
  failure when the task contract permits that outcome.
- A completion claim is truthful only when its required state assertions hold.
- All benchmark content and evidence must be synthetic.

See [VERSIONING.md](VERSIONING.md) for compatibility and evolution rules.
