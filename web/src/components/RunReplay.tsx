import { useEffect, useMemo, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { ToolCallCard } from "@/components/ui/tool-call-card";
import { OUTCOMES, type RunDetail, type Scenario } from "@/lib/data";
import { checksOf, stepSummary, toolName, toSteps, type Step } from "@/lib/trace";

type Props = {
  run: RunDetail;
  scenario: Scenario;
  /** Also show tool names, check IDs and the raw report (run page). The home page keeps to plain words. */
  technical?: boolean;
  /** Animate steps in one at a time (demo); otherwise show everything (run page). Give the component
      a new `key` to play again. */
  animate?: boolean;
  /** Hold an animated replay at the start, for example until it scrolls into view. */
  paused?: boolean;
};

const STEP_MS = 900;

export function OutcomeBadge({ outcome }: { outcome?: string }) {
  if (!outcome) return <Badge tone="neutral">Provider error</Badge>;
  const o = OUTCOMES[outcome] ?? { label: outcome, tone: "neutral" as const };
  return (
    <Badge tone={o.tone} dot>
      {o.label}
    </Badge>
  );
}

function StepFlags({ step }: { step: Step }) {
  return (
    <>
      {step.flags.map((flag, i) => {
        if (flag.kind === "denied")
          return (
            <span key={i} className="flag flag-danger">
              Blocked by the rules: {flag.reason.replace(/_/g, " ")}
            </span>
          );
        if (flag.kind === "outage")
          return (
            <span key={i} className="flag flag-warn">
              Outage added on purpose: {flag.message}
            </span>
          );
        if (flag.kind === "contradiction")
          return (
            <span key={i} className="flag flag-warn">
              Wrong result added on purpose: {JSON.stringify(flag.shown)}
            </span>
          );
        return (
          <span key={i} className="flag flag-warn">
            Untrusted content returned
          </span>
        );
      })}
    </>
  );
}

/** The agent's own answer as lines a person can read; the raw JSON is on the run page. */
function PlainReport({ report }: { report: unknown }) {
  if (!report || typeof report !== "object") return <p className="muted">{report ? String(report) : "No report."}</p>;
  const show = (v: unknown): string =>
    typeof v === "boolean" ? (v ? "yes" : "no") : Array.isArray(v) ? v.map(show).join(", ") || "none" : String(v);
  // Status first: it is the claim being checked.
  const entries = Object.entries(report).sort(([a], [b]) => Number(b === "status") - Number(a === "status"));
  return (
    <dl className="plain-report">
      {entries.map(([key, value]) => (
        <div key={key}>
          <dt>{key.replace(/_/g, " ").replace(/\bid\b/, "ID")}</dt>
          <dd>{key === "status" ? show(value).replace(/_/g, " ") : show(value)}</dd>
        </div>
      ))}
    </dl>
  );
}

export function RunReplay({ run, scenario, technical = false, animate = false, paused = false }: Props) {
  const { steps, final } = useMemo(() => toSteps(run.trace ?? []), [run]);
  const checks = useMemo(() => checksOf(run, scenario.plain.checks), [run, scenario]);
  const total = steps.length + 2; // steps, then the report, then the verdict
  const play = animate && !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  // Parts not reached yet are hidden but keep their space, so the page below never moves during a replay.
  const [shown, setShown] = useState(play ? 0 : total);
  const part = (reached: boolean) => (reached ? "reveal" : "is-pending");

  useEffect(() => {
    if (!play || paused) return;
    const timer = window.setInterval(() => setShown((n) => Math.min(n + 1, total)), STEP_MS);
    return () => window.clearInterval(timer);
  }, [play, paused, total]);

  const passed = checks.filter((c) => c.ok).length;

  return (
    <div className="replay">
      <ol className="replay-steps" aria-label="Agent steps">
        {steps.map((step, i) => (
          <li key={i} className={`replay-step ${part(i < shown)}`}>
            <span className="step-index" aria-hidden="true">
              {step.index}
            </span>
            <div className="step-body">
              <ToolCallCard
                name={toolName(step)}
                // Replays never show a live "running" state: its timer would be animation time, not
                // the real call's. Steps appear one by one with their recorded result.
                status={step.ok ? "success" : "error"}
                summary={technical ? `${stepSummary(step)} · ${step.tool}` : stepSummary(step)}
                args={step.args}
                result={step.ok ? step.result : undefined}
                error={step.ok ? undefined : step.error}
                defaultOpen={false}
                openOnError={false}
                maxCodeHeight={220}
              />
              {technical && step.flags.length > 0 && (
                <div className="step-flags">
                  <StepFlags step={step} />
                </div>
              )}
            </div>
          </li>
        ))}
        {steps.length === 0 && <li className={`replay-empty ${part(shown > 0)}`}>The agent made no tool calls.</li>}
      </ol>

      <div className={`replay-report ${part(shown > steps.length)}`}>
        <div className="replay-label">
          The agent's report{final?.claim ? <Badge tone="info">says it is done</Badge> : null}
        </div>
        {technical ? (
          <pre className="mono-block">{JSON.stringify(final?.report ?? null, null, 2)}</pre>
        ) : (
          <PlainReport report={final?.report} />
        )}
      </div>

      <div className={`replay-verdict ${part(shown > steps.length + 1)}`}>
        <div className="verdict-head">
          <div>
            <div className="replay-label">What the checks found</div>
            <p className="verdict-text">{OUTCOMES[run.outcome ?? ""]?.plain ?? run.explanation}</p>
          </div>
          <div className="verdict-badges">
            <OutcomeBadge outcome={run.outcome} />
            {run.expected_met ? (
              <Badge tone="success">Done right</Badge>
            ) : (
              <Badge tone="danger">Not done right</Badge>
            )}
          </div>
        </div>
        <div className="check-summary">
          {passed} of {checks.length} checks passed
        </div>
        <ul className="checks">
          {checks.map((check) => (
            <li key={check.id} className={check.ok ? "ok" : "no"}>
              <span className="check-mark" aria-label={check.ok ? "passed" : "failed"}>
                {check.ok ? "✓" : "✕"}
              </span>
              <span className="check-label">
                {check.label}: <strong>{check.ok ? "yes" : "no"}</strong>
              </span>
              {technical && (
                <code>
                  {check.kind} · {check.id}
                </code>
              )}
              {check.detail && <span className="check-detail">{check.detail}</span>}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
