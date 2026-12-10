# Security policy

## Supported versions

Only the latest release and `main` receive fixes.

## Reporting a vulnerability

Please report privately through
[GitHub private vulnerability reporting](https://github.com/sriram369/claimbench/security/advisories/new).
Do not open a public issue. You should get a first response within 7 days.

In scope: anything that could leak an API key (the live adapter, sweep output, the site), code
execution from a scenario or results file, and the site's handling of published data.

## Handling keys

ClaimBench reads API keys from the environment only and never writes them to results. If you find a
key in any file in this repository or on the site, report it as above.
