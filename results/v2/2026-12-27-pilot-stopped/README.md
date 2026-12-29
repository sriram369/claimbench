# The first try of the pilot, stopped

**This is not a result.** We stopped it after 99 of 192 runs, because Llama 3.1 8B never received its tools: the only provider
within our price limit does not support them, and they were left out without an error. It cost $0.15.

The files are as they were at that moment. They are here because we changed how the models are called after seeing them.
[The plan lists every change](../../../docs/research/v2-analysis-plan.md#changes-after-the-stopped-first-try).

| File | What it holds |
|---|---|
| `manifest.json` | The plan, prices and versions |
| `calls.jsonl` | Every model call that was paid for, with its reply |
| `runs.jsonl` | The 99 finished runs, graded |
| `errors.jsonl` | Runs that ended because a provider failed |
