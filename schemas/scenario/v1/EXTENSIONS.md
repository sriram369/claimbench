# Scenario contract 1.0 extension guidance

The 1.0 contract is closed by default: unknown fields are invalid. This prevents a
runtime-specific field from silently becoming part of the portable benchmark API.

Experimental, non-normative data may be placed in the top-level `extensions` object.
Every extension key must start with `x-` and use lowercase letters, digits, dots, or
hyphens, for example:

```json
{
  "extensions": {
    "x-example-lab.annotation": {
      "reviewed": true
    }
  }
}
```

Extensions must not:

- override or reinterpret a core field;
- encode a Python class, module, callable, import path, or object constructor;
- require network access or non-synthetic data for core validation;
- claim access to hidden chain-of-thought; or
- introduce a universal aggregate reliability score.

Consumers may preserve unknown `x-*` values but must not require them to evaluate the
core contract. A broadly useful extension should be proposed as a documented schema
addition. Optional backward-compatible additions require a minor schema release;
required or meaning-changing additions require a major release after 1.0 is frozen.
