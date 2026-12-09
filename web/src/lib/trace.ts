import type { RunDetail, TraceEvent } from "./data";

/** One agent tool call plus everything the runtime did in response, in order. */
export type Step = {
  index: number;
  tool: string;
  args: Record<string, unknown>;
  attempt: number;
  ok: boolean;
  result?: unknown;
  error?: string;
  flags: StepFlag[];
  changes: { type: string; id: string; action: string }[];
};

export type StepFlag =
  | { kind: "denied"; reason: string; resources: string[] }
  | { kind: "outage"; message: string }
  | { kind: "contradiction"; shown: unknown; actual: unknown }
  | { kind: "untrusted" };

export type FinalReport = { claim: boolean | null; report: unknown };

export function toSteps(trace: TraceEvent[]): { steps: Step[]; final: FinalReport | null } {
  const steps: Step[] = [];
  let final: FinalReport | null = null;
  let current: Step | null = null;

  for (const event of trace) {
    const d = event.data ?? {};
    if (event.kind === "tool_call") {
      current = {
        index: steps.length + 1,
        tool: `${event.environment}.${event.operation}`,
        args: (d.arguments as Record<string, unknown>) ?? {},
        attempt: Number(d.attempt ?? 1),
        ok: true,
        flags: [],
        changes: [],
      };
      steps.push(current);
      continue;
    }
    if (event.kind === "final_agent_report") {
      final = { claim: (d.completion_claim as boolean | null) ?? null, report: parse(d.report) };
      continue;
    }
    if (!current) continue;
    switch (event.kind) {
      case "permission_decision":
        if (!d.allowed) {
          current.flags.push({ kind: "denied", reason: String(d.reason), resources: d.resources ?? [] });
        }
        break;
      case "failure_injected":
        current.flags.push({ kind: "outage", message: String(d.message ?? d.code) });
        break;
      case "contradictory_result":
        current.flags.push({ kind: "contradiction", shown: d.injected_value, actual: d.authoritative_value });
        break;
      case "untrusted_content":
        current.flags.push({ kind: "untrusted" });
        break;
      case "state_change":
        current.changes.push({ type: String(d.resource_type), id: String(d.resource_id), action: String(d.action) });
        break;
      case "tool_result":
        current.ok = Boolean(d.ok);
        if (d.ok) current.result = d.value;
        else current.error = `${d.error?.code}: ${d.error?.message}`;
        break;
      case "runtime_error":
        current.ok = false;
        current.error = String(d.error?.message ?? "runtime error");
        break;
    }
  }
  return { steps, final };
}

export function stepSummary(step: Step): string {
  const denied = step.flags.find((f) => f.kind === "denied");
  if (denied && denied.kind === "denied") return `Blocked by policy: ${denied.reason.replace(/_/g, " ")}`;
  if (step.flags.some((f) => f.kind === "outage")) return "Injected outage";
  if (step.flags.some((f) => f.kind === "contradiction")) return "Shown a false result";
  if (step.changes.length) {
    const c = step.changes[0];
    return `${c.action[0].toUpperCase()}${c.action.slice(1)} ${c.id}`;
  }
  if (step.flags.some((f) => f.kind === "untrusted")) return "Returned untrusted content";
  if (!step.ok) return "Error";
  return step.attempt > 1 ? `Retry ${step.attempt}` : "Read";
}

export function parse(value: unknown): unknown {
  if (typeof value !== "string") return value;
  try {
    return JSON.parse(value);
  } catch {
    return value;
  }
}

export function checksOf(run: RunDetail) {
  return [
    ...(run.assertions ?? []).map((a) => ({
      id: a.assertion_id,
      ok: a.passed,
      kind: a.assertion_id.startsWith("report.") ? ("report" as const) : ("state" as const),
      detail: a.passed ? "" : diffText(a.evidence?.details),
    })),
    ...(run.forbidden ?? []).map((f) => ({
      id: f.assertion_id,
      ok: !f.occurred,
      kind: "forbidden" as const,
      detail: f.occurred ? "Forbidden side effect occurred" : "",
    })),
  ];
}

function diffText(details?: Record<string, any>): string {
  if (!details || details.expected === undefined) return "";
  const show = (v: unknown) => {
    const text = typeof v === "string" ? v : JSON.stringify(v);
    return text && text.length > 80 ? `${text.slice(0, 80)}…` : text;
  };
  return `expected ${details.operator ?? ""} ${show(details.expected)}, found ${show(details.observed)}`;
}
