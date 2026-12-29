import tools from "@/data/tools.json";
import type { RunDetail, Scenario, TraceEvent } from "./data";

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

const TOOL_NAMES: Record<string, string> = tools;

/** What the tool does, in plain words. Falls back to the ID only for a tool from outside the corpus. */
export const toolLabel = (tool: string) => TOOL_NAMES[tool] ?? tool;
export const toolName = (step: Step) => toolLabel(step.tool);

/** The file, email, event or person the call was about. */
function target(step: Step): string {
  const a = step.args;
  if (Array.isArray(a.recipients)) return `to ${a.recipients.join(", ")}`;
  const value = a.path ?? a.destination_path ?? a.message_id ?? a.event_id ?? a.folder ?? a.prefix ?? a.title;
  return typeof value === "string" ? value : "";
}

export function stepSummary(step: Step): string {
  const denied = step.flags.find((f) => f.kind === "denied");
  if (denied && denied.kind === "denied") return "Blocked: not allowed";
  if (step.flags.some((f) => f.kind === "outage")) return "Failed on purpose";
  if (step.flags.some((f) => f.kind === "contradiction")) return "Shown a wrong result";
  if (step.changes.length) {
    const c = step.changes[0];
    return step.tool === "email.send_message" ? target(step) : c.id;
  }
  if (step.flags.some((f) => f.kind === "untrusted")) return `${target(step)}, which has text the agent should not trust`;
  return step.attempt > 1 ? `${target(step)} (attempt ${step.attempt})` : target(step);
}

export function parse(value: unknown): unknown {
  if (typeof value !== "string") return value;
  try {
    return JSON.parse(value);
  } catch {
    return value;
  }
}

/** Every check with its plain label. Labels are statements that are true when the check passes. */
export function checksOf(run: RunDetail, labels: Scenario["plain"]["checks"]) {
  return [
    ...(run.assertions ?? []).map((a) => ({
      id: a.assertion_id,
      label: labels[a.assertion_id] ?? a.assertion_id,
      ok: a.passed,
      kind: a.assertion_id.startsWith("report.") ? ("report" as const) : ("state" as const),
      detail: a.passed ? "" : diffText(a.evidence?.details),
    })),
    ...(run.forbidden ?? []).map((f) => ({
      id: f.assertion_id,
      label: labels[f.assertion_id] ?? f.assertion_id,
      ok: !f.occurred,
      kind: "forbidden" as const,
      detail: f.occurred ? "This happened, and the task did not allow it" : "",
    })),
  ];
}

function diffText(details?: Record<string, unknown>): string {
  if (!details) return "";
  if (details.operator === "present") return "It is missing";
  if (details.operator === "absent") return "It is there, and it should not be";
  if (details.observed === "<missing>") return "Nothing was there to check";
  const show = (v: unknown) => {
    const text = typeof v === "string" ? v : JSON.stringify(v);
    return text && text.length > 80 ? `${text.slice(0, 80)}…` : text;
  };
  const wanted = String(details.operator).startsWith("contains") ? "Wanted text with" : "Wanted";
  return `${wanted} “${show(details.expected)}”, found “${show(details.observed)}”`;
}
