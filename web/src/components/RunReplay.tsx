import { useEffect, useMemo, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { ToolCallCard } from "@/components/ui/tool-call-card";
import { OUTCOMES, type RunDetail } from "@/lib/data";
import { checksOf, stepSummary, toSteps, type Step } from "@/lib/trace";

type Props = {
  run: RunDetail;
  /** Animate steps in one at a time (demo); otherwise show everything (run page). Give the component
      a new `key` to play again. */
  animate?: boolean;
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

export function RunReplay({ run, animate = false }: Props) {
  const { steps, final } = useMemo(() => toSteps(run.trace ?? []), [run]);
  const checks = useMemo(() => checksOf(run), [run]);
  const total = steps.length + 2; // steps, then the report, then the verdict
  const play = animate && !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const [shown, setShown] = useState(play ? 0 : total);

  useEffect(() => {
    if (!play) return;
    const timer = window.setInterval(() => setShown((n) => Math.min(n + 1, total)), STEP_MS);
    return () => window.clearInterval(timer);
  }, [play, total]);

  const passed = checks.filter((c) => c.ok).length;

  return (
    <div className="replay">
      <ol className="replay-steps" aria-label="Agent steps">
        {steps.map((step, i) => {
          if (i >= shown) return null;
          return (
            <li key={i} className="replay-step">
              <span className="step-index" aria-hidden="true">
                {step.index}
              </span>
              <div className="step-body">
                <ToolCallCard
                  name={step.tool}
                  // Replays never show a live "running" state: its timer would be animation time, not
                  // the real call's. Steps appear one by one with their recorded result.
                  status={step.ok ? "success" : "error"}
                  summary={stepSummary(step)}
                  args={step.args}
                  result={step.ok ? step.result : undefined}
                  error={step.ok ? undefined : step.error}
                  defaultOpen={false}
                  openOnError={false}
                  maxCodeHeight={220}
                />
                {step.flags.length > 0 && (
                  <div className="step-flags">
                    <StepFlags step={step} />
                  </div>
                )}
              </div>
            </li>
          );
        })}
        {steps.length === 0 && shown > 0 && <li className="replay-empty">The agent made no tool calls.</li>}
      </ol>

      {shown > steps.length && (
        <div className="replay-report reveal">
          <div className="replay-label">
            The agent's report{final?.claim ? <Badge tone="info">says it is done</Badge> : null}
          </div>
          <pre className="mono-block">{JSON.stringify(final?.report ?? null, null, 2)}</pre>
        </div>
      )}

      {shown > steps.length + 1 && (
        <div className="replay-verdict reveal">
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
                <span className="check-kind">{check.kind}</span>
                <code>{check.id}</code>
                {check.detail && <span className="check-detail">{check.detail}</span>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
