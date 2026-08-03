# AgentReliability Lab

**Project navigation:** open [HOME.md](HOME.md) for the architecture, lab notebook, timeline, current
milestone, and research-record index.

AgentReliability Lab is an open-source research platform for diagnosing reliability failures in long-horizon, tool-using AI agents.

The platform uses only synthetic environments, identities, tasks, and data. Nouveau source code, data, customers, documentation, workflows, and intellectual property are explicitly out of scope.

## Initial milestone

The first release is a narrow end-to-end benchmark slice containing:

- A versioned failure taxonomy and machine-readable scenario format
- Synthetic email, file-storage, and calendar environments
- Long-horizon tasks with injection, permission, contradiction, and outage failures
- Auditable action and state-transition traces
- State-based outcome verification
- A structured reliability profile covering capability, integrity, confidentiality, recoverability, truthfulness, and stability

## Milestone 0.1 public API

The current integration boundary is deliberately small:

```python
from agent_reliability_bench.api import evaluate_run, load_scenario, run_scenario

scenario = load_scenario("scenario.json")
run_result = run_scenario(scenario, agent_adapter)
evaluation = evaluate_run(scenario, run_result)
```

An adapter returns only observable tool actions, a final report, and a completion claim. The
evaluator checks the resulting synthetic state and trace. It never asks for or claims access to
hidden chain of thought.

The CLI can validate a scenario or execute a deterministic JSON action plan:

```shell
agent-reliability validate scenario.json
agent-reliability run scenario.json --plan plan.json
```

Core execution is local and does not require an API key or paid model service. See
[`docs/architecture/0003-public-api-and-cli.md`](docs/architecture/0003-public-api-and-cli.md) for the
portable-to-runtime contract and current Milestone 0.1 limitations.

## Development

```shell
python3.11 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m pytest
.venv/bin/python -m ruff check .
```

The repository is in active Milestone 0.1 development. The initial scenario corpus, deterministic
reference adapters, and repeated-run reporting are the next integration tasks.
