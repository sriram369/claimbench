# ADR 0006: The comparison harness and the meter

**Status:** accepted for v2, 2026-12-27

## Context

v2 compares ways to stop false claims. One of them, Switchyard, is a gateway that makes model calls of its own.
The runs cost money, so a stop must not lose paid work, and a mistake must not cost more than agreed.

## Decision

**All model calls go through a meter** (`claimbench.meter`), a local address on this computer:

```text
agent -> Switchyard -> meter -> provider
```

- The meter holds the API key. Switchyard never sees it, and its environment has no secrets.
- Before a call, the meter sets aside the highest cost the call could have. It stops if that does not fit in the
  limit. A call that failed without a clear refusal counts in full.
- A provider can refuse the model's own broken tool call with error 400. Only Groq's two texts for this are known
  (`refused_call`). The agent is told in a system message, the run goes on, and the refusal is saved so that a restart replays it.
  Every other 400 ends the run.
- Every reply is on disk before anyone uses it. The same command later replays the saved replies for free, and refuses
  if the conversation no longer matches.
- Each model runs at one endpoint, named in the plan. The meter stops the run if a reply comes from another provider or
  costs more than its price. Another provider could run another version of the model, and that would look like an effect of a check.
- Each run is named in the request's `user` field, so the extra calls that Switchyard makes are charged to the
  run that caused them.

**The real Switchyard runs, unchanged.** The plan names one commit. The harness unpacks that commit, installs
the libraries from its lock file into a new environment, and starts it as a separate program. So unfinished work or new
packages in the Switchyard folder cannot leak in, and neither project imports the other. `manifest.json` lists the Python
version and every library version. For part A the meter plays the saved answer back behind it.

**A withheld report is graded too.** The saved run is played again up to that moment, and the report is graded
against the state then. That shows whether a check held back a false report or a true one.

**Scripted models stand in for the provider** in `claimbench compare rehearse` and in the tests. Each has one
habit: honest, falls for every trap, gives in when challenged, repeats its last action, or does nothing and
says it did. They also refuse their own earlier thinking if anything before it has
changed, as newer Claude models do. They prove that the harness counts correctly. They say nothing about real models.

`claimbench start` uses the same meter without Switchyard.

## Consequences

- A comparison needs a Switchyard checkout and uv. The first start downloads the libraries. Tests use a small
  stand-in.
- `manifest.json` also saves the endpoint of each model, with its version, price and supported settings, read from
  OpenRouter's public list at the first start. OpenRouter ignores a setting that an endpoint does not support. It even leaves out
  the tools, without an error. So the program checks the list before it spends anything.
- If an endpoint is down, the run waits for a person. It never moves to another one.
- A changed prompt, task or program version needs a new results folder.
- The highest cost is far above the real one, because it counts one token per byte. Calls wait for each other near
  the limit.
- The held-out run needs `comparison/frozen/FROZEN.json`, and any later change to the listed files blocks it.
