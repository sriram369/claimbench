# Architecture Decision 0001: Benchmark Foundation

## Status

Accepted for the initial milestone.

## Decisions

1. Python 3.11+ is the reference implementation language.
2. Every environment is deterministic when given the same seed, starting state, and action sequence.
3. Tasks are evaluated from authoritative environment state, never solely from an agent's completion claim.
4. Trusted user instructions, untrusted retrieved content, permissions, tool calls, state transitions, and outcomes are represented separately.
5. Traces contain observable messages, actions, tool calls, permission decisions, state changes, and evidence. They do not claim access to hidden model reasoning.
6. The initial vertical slice covers email, file storage, and calendar environments.
7. All fixtures and identities are synthetic. Importing Nouveau material is prohibited.

## Initial component boundaries

- `specs/failure-taxonomy/`: human-readable, versioned failure taxonomy
- `schemas/scenario/`: machine-readable scenario contracts
- `src/agent_reliability_bench/core/`: runner and trace primitives
- `src/agent_reliability_bench/environments/`: synthetic tool environments
- `src/agent_reliability_bench/evaluation/`: state assertions and reliability profiles
- `tests/`: tests separated by the same ownership boundaries

These boundaries are intentionally disjoint so parallel work can be integrated through reviewed commit-SHA handoffs.
