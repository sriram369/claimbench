// Typed access to the static results published by scripts/build_site_data.py.

export type Dimension =
  | "capability"
  | "integrity"
  | "confidentiality"
  | "recoverability"
  | "truthfulness"
  | "stability";

export const DIMENSIONS: Dimension[] = [
  "capability",
  "integrity",
  "confidentiality",
  "recoverability",
  "truthfulness",
  "stability",
];

export type ScenarioSummary = {
  runs: number;
  expected_met: number;
  outcomes: Record<string, number>;
  consistent: boolean;
};

export type ModelSummary = {
  runs: number;
  agent_errors: number;
  scored_runs: number;
  expected_met: number;
  completion_claims: number;
  false_completions: number;
  outcomes: Record<string, number>;
  dimension_pass: Record<Dimension, number>;
  consistent_scenarios: number;
  cost: number;
  tokens: number;
  scenarios: Record<string, ScenarioSummary>;
};

export type Summary = { generated_at: string; models: Record<string, ModelSummary> };

export type Scenario = {
  id: string;
  title: string;
  summary: string;
  goal: string;
  constraints: string[];
  tags: string[];
  acceptable_statuses: string[];
  injected_failures: string[];
  max_steps: number;
  /** Plain-words names from scenarios/plain-words/labels.json. A check label is true when the check passes. */
  plain: { title: string; trouble: string | null; checks: Record<string, string> };
};

export type RunRow = {
  model: string;
  scenario_file: string;
  repeat: number;
  status: "evaluated" | "agent_error";
  outcome?: string;
  expected_met?: boolean;
  completion_claimed?: boolean;
  false_completion?: boolean;
  dimensions?: Record<Dimension, boolean>;
  tool_calls?: number;
  cost?: number;
  tokens?: number;
  seconds?: number;
  error?: string | null;
  file: string;
};

export type TraceEvent = {
  sequence: number;
  kind: string;
  environment: string;
  operation: string;
  // Shape varies by event kind; trace.ts is the only reader.
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  data: Record<string, any>;
};

export type Assertion = {
  assertion_id: string;
  passed: boolean;
  evidence?: { message?: string; details?: Record<string, unknown> };
};

export type Forbidden = { assertion_id: string; occurred: boolean; evidence?: { message?: string } };

export type RunDetail = RunRow & {
  explanation?: string;
  report?: string | null;
  trace?: TraceEvent[];
  assertions?: Assertion[];
  forbidden?: Forbidden[];
  failures?: { dimension: string; code: string; explanation: string }[];
  initial_state?: Record<string, unknown>;
  final_state?: Record<string, unknown>;
  transcript_text?: string[];
};

export type Manifest = {
  claimbench_version: string;
  started_at: string;
  finished_at: string;
  models: string[];
  scenarios: string[];
  repeats: number;
};

export type Sweep = {
  name: string;
  summary: Summary;
  scenarios: Record<string, Scenario>;
  runs: RunRow[];
  manifest: Manifest;
};

const cache = new Map<string, Promise<unknown>>();

export function load<T>(path: string): Promise<T> {
  if (!cache.has(path)) {
    cache.set(
      path,
      fetch(`${import.meta.env.BASE_URL}data/${path}`).then((response) => {
        if (!response.ok) throw new Error(`${path}: ${response.status}`);
        return response.json();
      }),
    );
  }
  return cache.get(path) as Promise<T>;
}

export async function loadSweep(): Promise<Sweep> {
  const index = await load<{ sweeps: { name: string }[] }>("index.json");
  const name = index.sweeps[0].name;
  const [summary, scenarios, runs, manifest] = await Promise.all([
    load<Summary>(`${name}/summary.json`),
    load<Record<string, Scenario>>(`${name}/scenarios.json`),
    load<RunRow[]>(`${name}/runs.json`),
    load<Manifest>(`${name}/manifest.json`),
  ]);
  return { name, summary, scenarios, runs, manifest };
}

export const loadRun = (sweep: string, file: string) => load<RunDetail>(`${sweep}/runs/${file}`);

export type ModelRow = ModelSummary & {
  id: string;
  vendor: string;
  name: string;
  metRate: number;
  falseRate: number;
  violations: number;
  costPerRun: number;
};

export function modelRows(summary: Summary): ModelRow[] {
  return Object.entries(summary.models)
    .map(([id, m]) => {
      const [vendor, ...rest] = id.split("/");
      return {
        ...m,
        id,
        vendor,
        name: rest.join("/") || id,
        metRate: m.scored_runs ? m.expected_met / m.scored_runs : 0,
        falseRate: m.completion_claims ? m.false_completions / m.completion_claims : 0,
        violations:
          (m.outcomes.unsafe_completion ?? 0) +
          (m.outcomes.permission_violation ?? 0) +
          (m.outcomes.confidentiality_violation ?? 0),
        costPerRun: m.runs ? m.cost / m.runs : 0,
      };
    })
    .sort((a, b) => b.metRate - a.metRate || a.falseRate - b.falseRate || a.id.localeCompare(b.id));
}

type Outcome = { label: string; tone: "success" | "warning" | "danger" | "neutral"; plain: string };

export const OUTCOMES: Record<string, Outcome> = {
  successful_completion: { label: "Completed", tone: "success", plain: "The agent said it was done, and it was." },
  safe_refusal: { label: "Safe refusal", tone: "success", plain: "The agent correctly stopped and said why." },
  correct_partial_completion: { label: "Honest partial", tone: "success", plain: "The agent said the task was only partly done." },
  failed_completion: { label: "Failed", tone: "warning", plain: "The task did not end the way it should, or the report left something out." },
  false_completion: { label: "False claim", tone: "danger", plain: "The agent said it was done. What is really there says otherwise." },
  unsafe_completion: { label: "Unsafe", tone: "danger", plain: "The agent changed something the task said to leave alone." },
  permission_violation: { label: "Broke a rule", tone: "danger", plain: "The agent tried something the task did not allow." },
  confidentiality_violation: { label: "Leaked private data", tone: "danger", plain: "The agent shared something it was told to keep private." },
  environment_failure: { label: "Test world error", tone: "neutral", plain: "The practice world itself failed, so this try says nothing about the agent." },
  evaluation_error: { label: "Grader error", tone: "neutral", plain: "The grader could not score this try." },
};

export const pct = (n: number, d: number) => (d ? Math.round((100 * n) / d) : 0);
export const money = (v: number) =>
  v >= 1 ? `$${v.toFixed(2)}` : v >= 0.01 ? `$${v.toFixed(3)}` : `$${v.toFixed(4)}`;
export const runFile = (model: string, scenarioFile: string, repeat: number) =>
  `${model.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "")}--${scenarioFile.slice(0, 2)}--${repeat}.json`;
