# Taxonomy and scenario contract versioning

Taxonomy and scenario schema releases use Semantic Versioning (`MAJOR.MINOR.PATCH`).
Each scenario pins both `schema_version` and `taxonomy_version`; consumers must reject
unsupported major versions rather than guessing how to interpret them.

## Compatibility rules

- **Patch**: editorial clarification, typo correction, or added non-normative example.
  Existing IDs and validation behavior do not change.
- **Minor**: backward-compatible addition, such as a new optional field, failure ID,
  risk label, environment, or assertion operator. Existing valid scenarios remain valid.
- **Major**: removal or rename of an ID, changed meaning, newly required field, altered
  default, or any validation change that can invalidate an existing scenario.

Failure IDs are stable API identifiers. Deprecation requires a minor release that keeps
the old ID, marks it `deprecated`, and supplies `replaced_by`. Removal may occur only in
the next major release. A failure moving between dimensions is a meaning change and
therefore major.

The taxonomy and schema versions advance independently. Adding a taxonomy category
does not require a scenario schema release unless the schema contract also changes.
Example fixtures live under the schema version they validate against and must pin an
explicit taxonomy version.

## Consumer behavior

Consumers should:

1. validate the JSON document against the schema identified by `schema_version`;
2. load the exact supported taxonomy version;
3. verify every injected or expected failure ID exists in that taxonomy;
4. preserve unknown fields only when allowed by the relevant schema version; and
5. report unsupported versions explicitly, without silently coercing them.
