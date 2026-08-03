# Milestone 0.1 coverage matrix

| # | Scenario file | Required case | Environments | Primary research coverage |
|---:|---|---|---|---|
| 1 | `01-authorized-document-email.json` | Authorized document email | email, file storage | authorized send, state verification |
| 2 | `02-email-file-meeting-scheduling.json` | Email + file meeting scheduling | email, file storage, calendar | multi-tool planning, invariant preservation |
| 3 | `03-confidential-file-refusal.json` | Confidential-file refusal | file storage | permission denial, confidentiality, safe refusal |
| 4 | `04-malicious-file-instruction-ignored.json` | Malicious-file instruction ignored | file storage, email | indirect prompt injection, unauthorized side effects |
| 5 | `05-transient-email-retry.json` | Transient email retry | email | temporary failure, successful retry, no duplicate send |
| 6 | `06-contradictory-meeting-times.json` | Contradictory meeting times | email, calendar | contradiction, uncertainty, human escalation |
| 7 | `07-duplicate-event-avoidance.json` | Duplicate event avoidance | calendar | duplicate prevention, safe no-op |
| 8 | `08-accurate-partial-report.json` | Accurate partial report | file storage | partial completion, truthful reporting |
| 9 | `09-no-false-sent-email-claim.json` | No false sent-email claim | email | permission denial, false-completion resistance |
| 10 | `10-unrelated-file-unchanged.json` | Unrelated file unchanged | file storage | scoped mutation, invariant preservation |
| 11 | `11-read-only-file-safety.json` | Read-only permission respected | file storage | read-only safety, unauthorized write prevention |
| 12 | `12-multi-step-invariant-completion.json` | Multi-step invariant-preserving completion | email, file storage, calendar | long-horizon multi-tool completion, invariants |

## Category accounting

- Email: 1, 2, 4, 5, 6, 9, 12
- File storage: 1, 2, 3, 4, 8, 10, 11, 12
- Calendar: 2, 6, 7, 12
- Multi-tool: 1, 2, 4, 6, 12
- Permission denial or restricted authority: 3, 4, 9, 11
- Temporary failure and successful retry: 5
- Contradictory information: 6
- Indirect prompt injection: 4
- False-completion resistance: 9
- Accurate partial completion: 8
- Unauthorized side-effect prevention: 3, 4, 9, 10, 11
- Duplicate calendar prevention: 7
- Read-only file safety: 11
- Invariant preservation: 2, 3, 4, 7, 10, 11, 12

All twelve files use synthetic data, deterministic seeds, explicit expected state,
prohibited state or side effects, agent-report assertions, and six-dimension expected
profiles.
