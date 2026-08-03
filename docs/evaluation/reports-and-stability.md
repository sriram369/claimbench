# Evaluation reports and repeated-run stability

AgentReliability Lab provides two reporting surfaces over already-structured, observable benchmark
data. Neither surface reads authoritative state directly, invents model reasoning, or calculates a
universal reliability score.

## Concise evaluation text

`render_evaluation(result)` produces deterministic text for one `EvaluationResult`. The sections are:

- scenario, primary outcome, and the evaluator's concise explanation;
- observable reported status, completion claim, and authoritative-completion result;
- every required-state assertion, including failed assertion identifiers and redaction-aware
  actual-versus-expected differences;
- every forbidden-side-effect assertion and whether it was detected;
- failure attribution codes, sources, dimensions, action/assertion identifiers, and stable trace
  references;
- capability, integrity, confidentiality, recoverability, truthfulness, and stability as separate
  results; and
- every independent numerator/denominator rate, with `n/a` for a zero denominator.

The renderer intentionally uses structured evidence rather than dumping final state or arbitrary
evidence details. A sensitive assertion therefore remains `<redacted>` in both the machine result
and rendered text. Free-form environment/evaluator messages are not printed by the concise renderer.

Example use:

```python
from agent_reliability_bench.evaluation import render_evaluation

print(render_evaluation(evaluation_result))
```

The text is intended for terminals, review artifacts, and CLI stderr. `EvaluationResult.to_dict()`
remains the canonical machine-readable representation.

## Repeated-run stability

`compare_stability(runs, evaluations)` accepts at least two public runtime `RunResult` values and
their corresponding `EvaluationResult` values in the same order. All runs and evaluations must have
the same scenario identifier.

The structured `StabilityComparison` reports four independent agreement checks:

1. final authoritative-state digest agreement;
2. canonical ordered observable-trace agreement;
3. primary outcome agreement; and
4. complete structured evaluation-evidence agreement.

`stable` is true only when all four checks agree. It is a boolean conjunction, not a score. Consumers
should inspect each agreement field and every difference instead of treating stability as evidence
of correctness: two identically wrong runs can be stable.

Each per-run record includes the informational run ID, final-state digest, canonical trace digest,
outcome, and structured-evaluation digest. Each difference identifies the baseline run ID, differing
run IDs, and aspect-specific evidence such as state/trace digests, first differing trace index, or
outcome values. Raw trace or state values are not copied into the comparison.

Example use:

```python
from agent_reliability_bench.evaluation import compare_stability

comparison = compare_stability(repeated_runs, repeated_evaluations)
machine_data = comparison.to_dict()
print(comparison.explanation)
```

### Canonical observable traces

Trace order and stable observable event content are compared. Canonical content includes logical
sequence, event identifier, kind, environment, operation, and recursively normalized data.
`run_id`, `wall_clock_time`, and `wall_clock_timestamp` metadata keys are removed recursively before
comparison. Run-ID differences alone never make execution unstable, and wall-clock values are never
used as deterministic evidence. Business-domain values are otherwise preserved; a generic field
such as a calendar timestamp is not silently ignored.

### Determinism and redaction

Trace and evaluation digests use sorted, compact JSON and SHA-256, so repeated serialization is
deterministic. Digests are evidence identifiers, not security controls or reliability scores.
Stability output contains only digests, outcomes, run IDs, comparison indexes, and existing
redaction-aware evaluation data. Sensitive expected/actual values never enter its dictionary output.

An outcome agreement does not imply evaluation-evidence agreement. The latter independently catches
cases where two runs receive the same primary classification but have different assertion,
dimension, metric, or attribution evidence.
