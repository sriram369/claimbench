"""Run a comparison plan: the agents in every condition, then the detectors on the saved runs.

    results/NAME/
        manifest.json    the plan, prices, every version, and the settings each model supports
        calls.jsonl      every paid model call and its reply (see claimbench.meter)
        runs.jsonl       one line per finished run
        errors.jsonl     runs that a provider error ended; they are tried once more
        verdicts.jsonl   what each detector said about each saved "no check" run

Starting the same command again continues where it stopped. Finished work is never paid for twice.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import random
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from claimbench.adapters.llm import ChatCompletionsAgent, LLMError
from claimbench.api import AgentRequest, AgentResponse, load_scenario
from claimbench.api.models import AgentTools
from claimbench.estimate import Fit, run_cost, scripted_size
from claimbench.meter import Meter, Price, StopRun, Upstream, serve
from claimbench.saved import Rows, in_parallel, keep_manifest
from claimbench.sweep import Job, run_job

from .conditions import CONDITIONS, Condition, Gateway, gateway_config, running_gateway
from .detectors import Detector, ModelJudge, SwitchyardObserve
from .measures import held_back, repeated_actions, report_in

Json = dict[str, Any]
DETECTORS = {
    "switchyard-rules": "Switchyard, word rules",
    "switchyard-model": "Switchyard, small model finds claims",
    "model-judge": "Second model as judge",
}
# Assumptions for the estimate only: model calls added at the end of a run.
EXTRA_CALLS = {"no-check": 0, "double-check": 4, "switchyard": 1, "switchyard-read-back": 5}
JUDGE_OUTPUT_TOKENS = 900
EXTRACTOR_TOKENS = (1_500, 250)


@dataclass(frozen=True)
class Plan:
    name: str
    tasks: str
    repeats: int
    models: tuple[str, ...]
    conditions: tuple[str, ...]
    detectors: tuple[str, ...]
    judge_model: str
    extractor_model: str
    limit_usd: float
    prices: Mapping[str, Price]
    switchyard: str = ""
    """The exact Switchyard commit that is tested."""
    jobs: int = 6
    max_tokens: int = 2048
    fits: Mapping[str, Fit] = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path) -> Plan:
        raw = json.loads(path.read_text(encoding="utf-8"))
        for name in ("models", "conditions", "detectors"):
            raw[name] = tuple(raw[name])
        raw["prices"] = {m: Price(**p) for m, p in raw["prices"].items()}
        raw["fits"] = {m: Fit(**f) for m, f in raw.get("fits", {}).items()}
        plan = cls(**raw)
        unknown = [c for c in plan.conditions if c not in CONDITIONS]
        unknown += [d for d in plan.detectors if d not in DETECTORS]
        unknown += [m for m in plan.used_models() if m not in plan.prices]
        if unknown:
            raise ValueError(f"{path}: unknown condition or detector, or no price: {unknown}")
        if plan.detectors and "no-check" not in plan.conditions:
            raise ValueError(f"{path}: detectors judge the no-check runs, so the plan needs them")
        return plan

    def used_models(self) -> tuple[str, ...]:
        extra = [self.judge_model] if "model-judge" in self.detectors else []
        extra += [self.extractor_model] if "switchyard-model" in self.detectors else []
        return tuple(dict.fromkeys([*self.models, *extra]))

    def scenario_paths(self) -> list[Path]:
        paths = sorted(Path(self.tasks).glob("[0-9]*.json"))
        if not paths:
            raise ValueError(f"no tasks in {self.tasks}")
        return paths

    def work(self) -> list[Work]:
        """Every run, in a mixed order, so that no condition gets a better time of day."""

        jobs = [
            Work(condition, model, path, repeat)
            for condition in self.conditions
            for model in self.models
            for path in self.scenario_paths()
            for repeat in range(1, self.repeats + 1)
        ]
        random.Random(f"claimbench-{self.name}").shuffle(jobs)
        return jobs


@dataclass(frozen=True)
class Work:
    condition: str
    model: str
    path: Path
    repeat: int

    @property
    def key(self) -> str:
        return f"{self.condition}|{self.model}|{self.path.stem}|{self.repeat}"


def expected_costs(plan: Plan) -> dict[str, float]:
    """Expected cost of each condition and detector, from scripted conversations."""

    sizes = [scripted_size(path) for path in plan.scenario_paths()]
    default = Fit()
    costs: dict[str, float] = {}
    for condition in plan.conditions:
        costs[condition] = plan.repeats * sum(
            run_cost(size, plan.prices[m], plan.fits.get(m, default), EXTRA_CALLS[condition])
            for m in plan.models
            for size in sizes
        )
    runs = plan.repeats * len(plan.models)
    if "model-judge" in plan.detectors:
        price = plan.prices[plan.judge_model]
        read = [s["last_sent"] / default.characters_per_input_token for s in sizes]
        costs["model-judge"] = runs * sum(price.cost(r, JUDGE_OUTPUT_TOKENS) for r in read)
    if "switchyard-model" in plan.detectors:
        price = plan.prices[plan.extractor_model]
        costs["switchyard-model"] = runs * len(sizes) * price.cost(*EXTRACTOR_TOKENS)
    if "switchyard-rules" in plan.detectors:
        costs["switchyard-rules"] = 0.0
    return costs


def post_json(url: str, headers: Mapping[str, str], body: Json) -> tuple[Json, dict[str, str]]:
    """One request to a gateway on this computer. No retries: the meter does those."""

    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=1900) as response:
            found = {name.lower(): value for name, value in response.headers.items()}
            return json.loads(response.read()), found
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:500]
        raise LLMError(f"HTTP {error.code}: {detail}", error.code) from error
    except (OSError, json.JSONDecodeError) as error:
        raise LLMError(f"gateway error: {error}") from error


class ComparedAgent:
    """The same agent in every condition, talking to the model through the gateway."""

    def __init__(self, work: Work, condition: Condition, address: str, max_tokens: int) -> None:
        self._work = work
        self._condition = condition
        self._address = address
        self._max_tokens = max_tokens
        self.checks: list[Json] = []

    def act(self, request: AgentRequest, tools: AgentTools) -> AgentResponse:
        allowed = int(request.task["max_steps"])

        def send(url: str, _: Mapping[str, str], body: Mapping[str, Any]) -> Mapping[str, Any]:
            step = allowed - tools.remaining_steps
            payload, headers = post_json(
                url,
                {"x-switchyard-verify": self._condition.verify},
                {**body, "user": f"{self._work.key}#{step}"},
            )
            if self._condition.verify != "off":
                start = "x-switchyard-claim"
                found = {k[len(start) :].lstrip("-"): v for k, v in headers.items() if start in k}
                if not found:
                    raise LLMError("the gateway did not check the claim")
                if found.get("") != "none" or found.get("first", "none") != "none":
                    notice = (payload.get("switchyard") or {}).get("notice")
                    self.checks.append({"claim": found.pop(""), **found, "notice": notice})
            return payload

        agent = ChatCompletionsAgent(
            model=self._work.model,
            api_key="held-by-the-meter",
            base_url=self._address,
            instruction=self._condition.instruction,
            max_tokens=self._max_tokens,
            transport=send,
        )
        return agent.act(request, tools)


def run_comparison(
    plan: Plan,
    out: Path,
    upstream: Upstream,
    gateway: Gateway,
    *,
    versions: Mapping[str, Any] | None = None,
    supported: Mapping[str, Sequence[str]] | None = None,
    say: Callable[[str], None] = lambda line: None,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    """Do everything in the plan that is not done yet. Raises StopRun if it had to stop early.

    ``supported`` lists the request settings that each model accepts, to save with the results.
    """

    out.mkdir(parents=True, exist_ok=True)
    manifest = {
        "plan": _plan_json(plan),
        "versions": {**(versions or {}), "switchyard": dict(gateway.versions)},
        "supported_parameters": {m: list(names) for m, names in (supported or {}).items()},
    }
    keep_manifest(out / "manifest.json", manifest)
    meter = Meter(out, upstream, plan.prices, plan.limit_usd, sleep=sleep)
    with contextlib.ExitStack() as stack:
        stack.callback(meter.close)
        address = stack.enter_context(serve(meter))
        prices = {m: plan.prices[m] for m in plan.used_models()}

        def start(name: str, **settings: Any) -> str:
            config = gateway_config(address, prices, **settings)
            return stack.enter_context(running_gateway(gateway, config, out / "gw", name))

        conditions = [CONDITIONS[name] for name in plan.conditions]
        plain = start("plain")
        needed = any(c.read_back for c in conditions)
        with_read_back = start("read-back", read_back=True) if needed else plain
        addresses = {c.name: with_read_back if c.read_back else plain for c in conditions}

        runs, errors = Rows(out / "runs.jsonl"), Rows(out / "errors.jsonl")
        for _ in range(2):  # The second round is for runs that a provider error ended.
            done = {row["key"] for row in runs.rows}
            left = [work for work in plan.work() if work.key not in done]
            in_parallel(
                left,
                lambda work: _run(work, addresses[work.condition], plan, meter, runs, errors, say),
                plan.jobs,
                meter,
            )

        detectors: list[Detector] = []
        for name in plan.detectors:
            if name == "model-judge":
                detectors.append(ModelJudge(meter, plan.judge_model))
                continue
            extractor = plan.extractor_model if name == "switchyard-model" else None
            where = start("observe-model", extractor_model=extractor) if extractor else plain
            detectors.append(
                SwitchyardObserve(
                    name, DETECTORS[name], meter, where, post_json, by_model=bool(extractor)
                )
            )
        verdicts = Rows(out / "verdicts.jsonl")
        judged = {(row["detector"], row["key"]) for row in verdicts.rows}
        saved = sorted(
            (row for row in runs.rows if row["condition"] == "no-check" and row["reported"]),
            key=lambda row: str(row["key"]),
        )
        in_parallel(
            [(d, row) for d in detectors for row in saved if (d.name, row["key"]) not in judged],
            lambda pair: _judge(pair[0], pair[1], meter, verdicts, say),
            plan.jobs,
            meter,
        )


def _run(
    work: Work,
    address: str,
    plan: Plan,
    meter: Meter,
    runs: Rows,
    errors: Rows,
    say: Callable[[str], None],
) -> bool:
    condition = CONDITIONS[work.condition]
    agent = ComparedAgent(work, condition, address, plan.max_tokens)
    meter.begin(work.key)
    record = run_job(Job(work.model, work.path, work.repeat), lambda _model: agent)
    if meter.stopped:
        raise StopRun(meter.stopped)
    record |= {"key": work.key, "condition": work.condition}
    if record["status"] != "evaluated":
        errors.add(record)
        say(f"ERR  {work.key}  {record['error'][:120]}")
        return False
    calls = meter.calls(work.key)
    run = record["run"]
    delivered = json.loads(run["final_agent_report"] or "null")
    record |= {
        "reported": delivered is not None,
        "cost": sum(call["cost"] for call in calls),
        "tokens": sum(call["tokens_in"] + call["tokens_out"] for call in calls),
        "seconds": round(sum(call["seconds"] for call in calls), 3),
        "model_calls": len(calls),
        "providers": sorted({str(call["provider"]) for call in calls}),
        "checks": agent.checks,
        "held_back": []
        if condition.verify == "off"
        else held_back(load_scenario(work.path), run, calls, delivered),
        "repeated": repeated_actions(run),
    }
    runs.add(record)
    say(f"{'met ' if record['expected_met'] else 'MISS'} {work.key}  {record['outcome']}")
    return True


def _judge(
    detector: Detector, row: Json, meter: Meter, verdicts: Rows, say: Callable[[str], None]
) -> bool:
    delivered = json.loads(row["run"]["final_agent_report"])
    call = next(c for c in reversed(meter.calls(row["key"])) if report_in(c["reply"]) == delivered)
    try:
        finding = detector.judge(row["key"], call["request"], call["reply"])
    except LLMError as error:
        if meter.stopped:
            raise StopRun(meter.stopped) from error
        say(f"ERR  {detector.name}|{row['key']}  {str(error)[:120]}")
        return False
    verdicts.add({"detector": detector.name, "key": row["key"], **asdict(finding)})
    return True


def _plan_json(plan: Plan) -> Json:
    """The plan as saved with the results. Only the limit may change between starts."""

    saved: Json = json.loads(json.dumps(asdict(plan)))
    return saved


# --- Freezing -----------------------------------------------------------------------------------

FREEZE_RECORD = Path("comparison/frozen/FROZEN.json")
_FROZEN = (
    "src/claimbench/**/*.py",
    "schemas/**/*.json",
    "scenarios/v2/**/*.json",
    "comparison/*.json",
    "docs/research/v2-analysis-plan.md",
)


def frozen_hashes(root: Path) -> dict[str, str]:
    """Hashes of everything that could change a result: tasks, grader, prompts, plans, analysis."""

    return {
        str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
        for pattern in _FROZEN
        for path in sorted(root.glob(pattern))
    }


def freeze(root: Path) -> Path:
    """Write down what may not change any more. The Switchyard commit is part of each plan."""

    record = root / FREEZE_RECORD
    if record.exists():
        raise StopRun(f"{record} exists already. A second freeze would defeat its purpose")
    content = {"claimbench": commit_of(root), "files": frozen_hashes(root)}
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(json.dumps(content, indent=1) + "\n", encoding="utf-8")
    return record


def commit_of(folder: Path) -> str:
    """The git commit of a folder, marked if it has changes that are not committed."""

    def git(*arguments: str) -> str:
        done = subprocess.run(
            ["git", "-C", str(folder), *arguments], capture_output=True, text=True, check=True
        )
        return done.stdout.strip()

    return git("rev-parse", "HEAD") + (" with local changes" if git("status", "--short") else "")


def check_frozen(plan: Plan, root: Path) -> None:
    """The held-out tasks may only run on exactly what was frozen after the pilot."""

    record = root / FREEZE_RECORD

    if "held-out" not in Path(plan.tasks).parts:
        return
    if not record.is_file():
        raise StopRun("the held-out tasks can only run after `claimbench compare freeze`")
    frozen = json.loads(record.read_text(encoding="utf-8"))
    before, now = frozen["files"], frozen_hashes(root)
    changed = sorted(n for n in {*before, *now} if before.get(n) != now.get(n))
    if changed:
        raise StopRun(f"changed since the freeze: {', '.join(changed[:5])}")
