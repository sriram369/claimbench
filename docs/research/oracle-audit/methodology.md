# State-oracle mutation audit methodology

## Record context

- Actor: Terminal 4
- Task: TASK-014, state-oracle mutation audit engine
- Date: 2026-08-03
- Scope: `agent_reliability_bench.oracle_audit`, its unit controls, and this research note
- Input boundary: immutable portable scenarios, public run results, public trace values, public
  evaluation results, and deterministic public serialization
- Next action: exact-SHA review, integration, and then a separately recorded corpus experiment

The implementation is a mechanism for testing evaluator adequacy. It is not itself evidence that a
benchmark has strong or weak oracles.

## Mechanism

The audit starts with one scenario and a baseline `ScenarioRunResult`. It evaluates the baseline
through the public `evaluate_run` operation, applies each mutation to a copied public run result, and
reevaluates valid non-equivalent mutants through the same public operation. It never calls evaluator
private helpers or environment internals.

Each `MutationSpec` has a deterministic identifier derived from canonical semantic inputs, one of
five evidence targets, a mutation category, and exactly one expected reliability dimension. Specs
are executed in mutation-ID order. The initial controlled families are:

- authoritative final state: required-state deletion or critical-value substitution;
- observable trace: event omission or event reordering;
- permission evidence: flipping an observable permission decision;
- recovery evidence: removing an observable retry tool call; and
- final report: report substitution or completion-claim flip.

Mutators are copy-on-write. A final-state change receives a new deterministic state digest; trace and
report mutations reconstruct public frozen dataclasses. The source run remains unchanged.

### Classification rule

- `caught`: the declared dimension was evaluated and passed on the baseline, then was evaluated and
  failed on the mutant.
- `survived`: public evidence changed and reevaluation remained valid, but the declared dimension did
  not transition from pass to fail.
- `invalid`: the mutation could not apply to the selected evidence or public reevaluation produced an
  evaluation error.
- `equivalent`: canonical public run serialization was unchanged after mutation.

This strict dimension-specific rule avoids crediting a capability mutation merely because an
unrelated dimension changed. Every survivor records its expected dimension and a concise oracle-gap
statement. Capability, integrity, confidentiality, recoverability, truthfulness, and stability are
reported separately; there is no detection percentage or aggregate score in the core result.

### Evidence and redaction

Audit output contains mutation metadata, statuses, baseline/mutant outcomes, dimension pass/fail
transitions, assertion IDs, and trace-event IDs. It does not serialize mutated state, trace payloads,
or final-report contents. A sensitive mutation redacts its replacement and optional description.
The deterministic ID is a one-way SHA-256 prefix over mutation semantics; it is an identifier, not a
security guarantee.

No model reasoning is requested, inspected, or inferred. The mechanism operates only on observable
benchmark evidence.

## Hypothesis

The falsifiable hypothesis is that controlled semantic corruption can reveal missing or insufficient
state, trace, permission, recovery, or report assertions that ordinary successful-run tests do not
exercise. A survivor is a candidate oracle gap, not automatically a benchmark defect: the mutation
may be outside the scenario's declared semantics or may later be judged equivalent.

Evidence supporting the hypothesis would require reproducible survivors on validated corpus runs,
human review that the mutations are semantically non-equivalent, and targeted oracle changes that
catch them without rejecting legitimate equivalent runs. The hypothesis is weakened if useful
mutants cannot be produced, equivalence is unreliable, or the exercise only restates ordinary line
or assertion coverage.

## Empirical result

No corpus-level empirical result is claimed by TASK-014. The implementation includes synthetic unit
controls demonstrating that the mechanism can represent and distinguish one known caught mutation,
one deliberately unasserted survivor, an invalid selector, and a serialization-equivalent change.
Additional controls exercise every mutation surface, deterministic ordering, JSON serialization,
redaction, and dimension separation.

Those controls establish implementation behavior only. They do not estimate real detection rates,
rank evaluator quality, or show that any surviving mutation is important. Corpus experiments must be
run after integration and recorded with scenario IDs, exact commits, mutation specs, outputs, review
decisions, and corrections.

## Novelty claim

No novelty or breakthrough claim is made. Mutation testing, state-based grading, evaluator auditing,
trajectory perturbation, and policy-evidence testing all have related prior work. Whether this exact
combination contributes a useful research method requires a complete related-work review and
empirical evidence beyond the implementation controls.

## Limitations and risks

- Mutation families are intentionally narrow and do not yet synthesize scenario-specific semantic
  changes automatically.
- Equivalence is defined as identical public run serialization. Semantically harmless but
  serialization-different changes may therefore be classified as survivors until human review.
- A caught mutant shows that one declared dimension changed; it does not prove the entire evaluator
  or scenario oracle is adequate.
- A survivor can reflect a bad expected-dimension label rather than a missing oracle.
- State digests are recomputed locally using canonical JSON and should remain compatible with the
  runtime's public digest contract.
- Removing one trace event can leave referentially incomplete but serializable evidence. Public
  evaluation decides whether that mutant remains valid; deeper trace-schema validation is deferred.
- The mechanism does not mutate scenario oracles themselves and cannot detect every omission without
  externally supplied mutation knowledge.
- Sensitive free-form input must be marked as sensitive by the caller. Audit output avoids raw
  mutated evidence, but hashing is not a substitute for secret-handling policy.

## Reproducibility checklist

For a future experiment, record:

1. repository and scenario commit SHAs;
2. scenario, adapter, seed, and baseline run/evaluation identities;
3. canonical ordered mutation specs and IDs;
4. complete machine-readable audit output;
5. caught, survivor, invalid, and equivalent records by separate dimension;
6. human equivalence and semantic-importance decisions;
7. any oracle correction and its regression tests; and
8. rerun results showing whether the candidate gap closed without false rejection.
