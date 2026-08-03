# Review records

Every integrated contribution receives a review record containing:

- Task and worker terminal
- Exact reviewed commit SHA
- Base SHA and changed-path ownership audit
- Interface and security findings
- Commands and tests run by the worker and Terminal 1
- Requested corrections and their follow-up SHA
- Final acceptance or rejection decision
- Integration commit SHA

Review records never treat a branch name, uncommitted diff, or textual completion claim as proof of
the reviewed state.
