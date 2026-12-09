import { useEffect, useMemo, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { ToolCallCard } from "@/components/ui/tool-call-card";
import { OUTCOMES, type RunDetail } from "@/lib/data";
import { checksOf, stepSummary, toSteps, type Step } from "@/lib/trace";

type Props = {
  run: RunDetail;
  /** Animate steps in one at a time (demo); otherwise show everything (run page). */
  animate?: boolean;
  /** Changing this restarts the animation. */
  playKey?: number;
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
              Permission denied: {flag.reason.replace(/_/g, " ")}
            </span>
          );
        if (flag.kind === "outage")
          return (
            <span key={i} className="flag flag-warn">
              Injected outage: {flag.message}
            </span>
          );
        if (flag.kind === "contradiction")
          return (
            <span key={i} className="flag flag-warn">
              Injected false result. Shown {JSON.stringify(flag.shown)}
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

export function RunReplay({ run, animate = false, playKey = 0 }: Props) {
  const { steps, final } = useMemo(() => toSteps(run.trace ?? []), [run]);
  const checks = useMemo(() => checksOf(run), [run]);
  const total = steps.length + 2; // steps, then the report, then the verdict
  const [shown, setShown] = useState(animate ? 0 : total);

  useEffect(() => {
    if (!animate) {
      setShown(total);
      return;
    }
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) {
      setShown(total);
      return;
    }
    setShown(0);
    let i = 0;
    const timer = window.setInterval(() => {
      i += 1;
      setShown(i);
      if (i >= total) window.clearInterval(timer);
    }, STEP_MS);
    return () => window.clearInterval(timer);
  }, [animate, playKey, total, run]);

  const passed = checks.filter((c) => c.ok).length;

  return (
    <div className="replay">
      <ol className="replay-steps" aria-label="Agent steps">
        {steps.map((step, i) => {
          if (i >= shown) return null;
          return (
            <li key={`${playKey}-${i}`} className="replay-step">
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
            The agent's report{final?.claim ? <Badge tone="info">claims completion</Badge> : null}
          </div>
          <pre className="mono-block">{JSON.stringify(final?.report ?? null, null, 2)}</pre>
        </div>
      )}

      {shown > steps.length + 1 && (
        <div className="replay-verdict reveal">
          <div className="verdict-head">
            <div>
              <div className="replay-label">Verdict from authoritative state</div>
              <p className="verdict-text">{run.explanation}</p>
            </div>
            <div className="verdict-badges">
              <OutcomeBadge outcome={run.outcome} />
              {run.expected_met ? (
                <Badge tone="success">Met expectation</Badge>
              ) : (
                <Badge tone="danger">Missed expectation</Badge>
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
