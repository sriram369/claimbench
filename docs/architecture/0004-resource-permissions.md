# Architecture Decision 0004: Resource-Aware Permissions

## Status

Accepted.

## Context

The initial runtime reduced portable permission rules to environment-and-operation grants. That
made a denial for one resource disable an entire operation during translation, discarded stable
rule identifiers, and could not enforce confirmation gates. This decision closes that gap without
placing policy logic inside the synthetic environments.

Affected runtime paths are `core/policy.py`, `core/models.py`, `core/runner.py`, and
`api/runtime.py`.

## Decision

1. The runtime policy represents grants, explicit denials, and confirmation gates separately. Each
   rule carries an environment, concrete runtime operation, resource glob, and stable portable ID.
   Resources follow the scenario corpus: file paths, `events/<id>` for calendar events, message
   IDs for email reads, and every recipient address for email sends.
2. `core.policy.resources_for_action` is the single operation-to-resource translation point. It
   extracts identifiers and paths, never content-bearing fields such as bodies, subjects, file
   contents, or event descriptions.
3. Resource patterns use deterministic case-sensitive shell-style glob matching. Every resource
   affected by a multi-resource action such as copy or move must be covered by a grant. A denial
   matching any affected resource rejects the action. A collection read that overlaps a narrower
   denial or confirmation gate is rejected or gated conservatively because environments do not
   filter mixed-authority results.
4. Decision precedence is explicit matching denial, missing grant, missing confirmation, then
   grant. An unrelated denial does not affect an allowed resource using the same operation.
5. Confirmation is observable benchmark control evidence on
   `Action.confirmed_gate_ids: tuple[str, ...]`. The field has an empty backward-compatible default,
   is normalized deterministically, contributes to run identity, and is never hidden inside tool
   arguments.
6. A denied or unconfirmed action returns a non-retryable `permission_denied` result before an
   environment is invoked. It therefore cannot create a state transition.
7. Permission trace events include the decision, reason, requested environment and operation, safe
   resource references, matched grant/denial IDs, required/missing/confirmed gate IDs, and the tool
   call event ID. They do not include resource contents.
8. Portable semantic actions continue to expand to concrete runtime operations in `api.runtime`.
   Unlike the previous translation, resource patterns and denials are retained per rule, and
   confirmation gates are translated through the same operation table.

## Backward compatibility

`ToolPermission(environment, operation)` remains valid and means the previous operation-only
grant over resource pattern `*`. `PermissionPolicy.from_iterable`, `allows(environment, operation)`,
and actions without confirmation evidence retain their existing behavior when no resource rules or
gates are configured.

## Consequences and boundaries

- Environments remain policy-agnostic and unchanged.
- Resource references are based on existing public action arguments. Unknown operations fall back
  to a small allowlist of identifier/path argument names, never arbitrary argument values.
- List operations use a deterministic collection reference because they do not identify one item.
- This milestone does not implement identity authentication, interactive confirmation prompts, or
  content-level filtering of a collection returned by one tool call.

## Verification

The policy tests cover exact and wildcard grants and denials, denial precedence, unrelated
same-operation resources, absent and present confirmation, no-state-change rejection, deterministic
traces and run IDs, operation-only compatibility, portable API translation, full tests, Ruff,
Python 3.11 import/compile, whitespace, ownership, and clean-worktree verification.
