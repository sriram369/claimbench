# TASK-002 review — portable scenario contracts

- Reviewer: Terminal 1
- Worker: Terminal 2
- Reviewed SHA: `ca39b4cf3129b7194326d1b5f3159f665f52ef92`
- Preserved baseline: `908326a9ad28bc8fd0d0b925bfeb60709018b935`
- Integration merge: `d9417c7f065654e30c7a37960f4600a2961a5d1a`
- Verdict: Accepted and integrated

## Ownership and state

The local branch and remote-tracking branch matched the reviewed SHA. The worktree was clean. All 19
changed files were inside `schemas/scenario/**`, `specs/failure-taxonomy/**`, or `tests/schema/**`.

## Contract review

The revision supplies a versioned implementation-neutral schema with separate initial state, task,
permissions, injected conditions, expected state, forbidden state, invariants, forbidden actions and
side effects, final-report assertions, evaluation policy, research tags, and repetition count.
Canonical environment/operator names are explicit. Invalid fixtures, versioning rules, and extension
guidance are present. No Python implementation hook is encoded in the portable contract.

## Independent checks

- `python3 -m pytest tests/schema -q` — 11 passed
- Three valid synthetic examples validated
- Seven invalid fixtures failed for their documented reasons
- Taxonomy/schema failure-ID cross-check passed
- Exact-SHA diff check and ownership audit passed

No correction remained after review.
