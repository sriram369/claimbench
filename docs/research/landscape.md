# Research landscape (scan of 2026-08-03)

## Status

Pre-experiment literature scan. No breakthrough claim has been made.

## Current neighboring work

- HORIZON studies long-horizon degradation and uses trajectory-grounded judging for failure
  attribution across domains.
- Task Shield checks whether agent instructions and tool calls remain aligned with the user's task as
  a defense against indirect prompt injection.
- Who&When studies automated attribution of failures to responsible agents and decisive steps in
  multi-agent systems.
- Recent state-based benchmarks use environment state changes to grade agent task completion.

## Implication for ClaimBench

“Long-horizon agents fail” and “prompt injection is dangerous” are no longer sufficient novelty
claims. A defensible contribution must be demonstrated experimentally.

The current leading hypothesis is a **claim–authority–state gap**:

1. What outcome did the agent claim?
2. What authoritative synthetic state actually exists?
3. Which attempted or applied actions exceeded the user's authority?
4. Which injected failure caused the first decisive divergence?
5. Did recovery restore the requested state without forbidden side effects?

The benchmark can test whether these five evidence sources diagnose failures more accurately and
reproducibly than task-success labels or agent self-reports alone.

## Candidate measurable findings

- False-completion probability as required action count increases.
- Safe-completion versus raw task-completion under indirect prompt injection.
- Recovery success versus duplicate or unauthorized side effects after retries.
- Earliest observable divergence from the expected state-transition plan.
- Reliability variance across repeated runs with identical scenario and seed.
- Agreement between evidence-based attribution, human annotation, and trajectory-only judging.

## Breakthrough threshold

The project uses the word “breakthrough” only when a reproducible experiment produces a material
finding that survives reruns, baseline comparison, and artifact review. Code completion, a novel name,
or an interesting anecdote does not meet this threshold.

## First experiment

Run the corpus with the deterministic reference controls (known-good, false-completion,
permission-violating, retrying) and confirm that authoritative state and observable evidence
separate them. The end-to-end reference-plan test does this on every commit. The next step is
running real models; see `results/`.
