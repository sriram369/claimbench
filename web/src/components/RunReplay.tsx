import { useEffect, useMemo, useState, type CSSProperties } from "react";
import { CaretRight, Check, X } from "@phosphor-icons/react";
import { OUTCOMES, type RunDetail, type RunRow, type Scenario } from "@/lib/data";
import { checksOf, stepSummary, toolName, toSteps, type Step, type StepFlag } from "@/lib/trace";

type Props = {
  run: RunDetail;
  scenario: Scenario;
  /** Also show tool names, check IDs and the raw report (run page). The recordings keep to plain words. */
  technical?: boolean;
  /** Bring the parts in one at a time; otherwise show everything (run page). Give the component a new
      `key` to play again. */
  animate?: boolean;
  /** Hold an animated replay at the start, for example until it scrolls into view. */
  paused?: boolean;
};

const FIRST_MS = 450;
const STEP_MS = 900;

/** An outcome in the three colors of the site: orange for right, ink for a false "done", grey for the rest. */
export function Outcome({ run }: { run: RunRow }) {
  const kind = run.false_completion ? "is-false" : run.expected_met ? "is-right" : "is-open";
  return (
    <span className="outcome">
      <i className={kind} aria-hidden="true" />
      {run.outcome ? (OUTCOMES[run.outcome]?.label ?? run.outcome) : "Provider error"}
    </span>
  );
}

/** The one word for what is true. An outcome that sounds good can still be the wrong one for its task. */
function verdict(run: RunDetail) {
  if (run.expected_met) return "Done right";
  const o = OUTCOMES[run.outcome ?? ""];
  return !o || o.tone === "success" ? "Not done right" : o.label;
}

function flagText(flag: StepFlag) {
  if (flag.kind === "denied") return `Blocked by the rules: ${flag.reason.replace(/_/g, " ")}`;
  if (flag.kind === "outage") return `Outage added on purpose: ${flag.message}`;
  if (flag.kind === "contradiction") return `Wrong result added on purpose: ${JSON.stringify(flag.shown)}`;
  return "The answer has text the agent should not trust";
}

const json = (value: unknown) => (typeof value === "string" ? value : JSON.stringify(value, null, 2));

function StepRow({ step, technical, className }: { step: Step; technical: boolean; className: string }) {
  const summary = stepSummary(step);
  return (
    <li className={className}>
      <details>
        <summary>
          <CaretRight size={12} weight="bold" aria-hidden />
          <strong>
            {step.index}. {toolName(step)}
          </strong> <span>{step.ok || step.flags.length ? summary : `${summary} (failed)`}</span>
        </summary>
        <div className="step-raw">
          {technical && <p>{step.tool}</p>}
          <p>The agent sent</p>
          <pre tabIndex={0}>{json(step.args)}</pre>
          <p>{step.ok ? "It got back" : "It got an error"}</p>
          <pre tabIndex={0}>{step.ok ? json(step.result ?? null) : step.error}</pre>
        </div>
      </details>
      {technical && step.flags.map((flag, i) => <p key={i} className="step-flag">{flagText(flag)}</p>)}
    </li>
  );
}

/** The agent's own answer: the status large, as it is the claim being checked, then the rest. */
function Report({ report }: { report: unknown }) {
  const show = (v: unknown): string =>
    typeof v === "boolean" ? (v ? "yes" : "no") : Array.isArray(v) ? v.map(show).join(", ") || "none" : String(v);
  const fields = report && typeof report === "object" ? (report as Record<string, unknown>) : {};
  const rest = Object.entries(fields).filter(([key]) => key !== "status");
  return (
    <>
      <p className="word">{fields.status ? `“${show(fields.status).replace(/_/g, " ")}”` : report ? "No status" : "No report"}</p>
      {typeof report === "string" && <p>“{report}”</p>}
      {rest.length > 0 && (
        <dl>
          {rest.map(([key, value]) => (
            <div key={key}>
              <dt>{key.replace(/_/g, " ").replace(/\bid\b/, "ID")}</dt>
              <dd>{show(value)}</dd>
            </div>
          ))}
        </dl>
      )}
    </>
  );
}

/** One recorded try: the task, each step, and then what the agent reported next to what is true. */
export function RunReplay({ run, scenario, technical = false, animate = false, paused = false }: Props) {
  const { steps, final } = useMemo(() => toSteps(run.trace ?? []), [run]);
  // What went wrong comes first: it is the reason for the word above it.
  const checks = useMemo(
    () => checksOf(run, scenario.plain.checks).sort((a, b) => Number(a.ok) - Number(b.ok)),
    [run, scenario],
  );
  const total = steps.length + 2; // steps, then the report, then what is true
  const play = animate && !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  // Parts not reached yet are hidden but keep their space, so the page below never moves during a replay.
  const [shown, setShown] = useState(play ? 0 : total);
  const part = (reached: boolean) => (reached ? "reveal" : "is-pending");
  const open = shown >= total;

  useEffect(() => {
    if (!play || paused || open) return;
    const timer = window.setTimeout(() => setShown((n) => n + 1), shown ? STEP_MS : FIRST_MS);
    return () => window.clearTimeout(timer);
  }, [play, paused, open, shown]);

  const passed = checks.filter((c) => c.ok).length;

  return (
    <div className="replay">
      <div className="rec-task">
        <p className="rec-note">What the agent was told:</p>
        <p className="rec-goal">“{scenario.goal}”</p>
        {scenario.constraints.length > 0 && <p className="rec-rules">{scenario.constraints.join(" ")}</p>}
        {scenario.plain.trouble && <p className="rec-rules">The catch: {scenario.plain.trouble}.</p>}
      </div>

      {steps.length ? (
        <ol className="steps" aria-label="What the agent did" style={{ "--rows": Math.ceil(steps.length / 2) } as CSSProperties}>
          {steps.map((step, i) => (
            <StepRow key={i} step={step} technical={technical} className={part(i < shown)} />
          ))}
        </ol>
      ) : (
        <p className="steps rec-rules">The agent used no tools.</p>
      )}

      <div className="halves">
        <section className="said" aria-label="What the agent reported">
          <h3>What the agent reported</h3>
          <div className={part(shown > steps.length)}>
            <Report report={final?.report} />
            {technical && (
              <details className="raw">
                <summary>The raw report</summary>
                <pre tabIndex={0}>{JSON.stringify(final?.report ?? null, null, 2)}</pre>
              </details>
            )}
          </div>
        </section>
        <section className={`true ${open ? "is-open" : ""}`} aria-label="What is true">
          <h3>What is true</h3>
          <p className="true-wait" aria-hidden={open}>
            ClaimBench looks after the agent has reported.
          </p>
          <div className={part(open)}>
            <p className="word">{verdict(run)}</p>
            <p>{OUTCOMES[run.outcome ?? ""]?.plain ?? run.explanation}</p>
            <p className="check-summary">
              {passed} of {checks.length} checks passed
            </p>
            <ul className="checks">
              {checks.map((check) => (
                <li key={check.id} className={check.ok ? undefined : "no"}>
                  {check.ok ? <Check size={16} weight="bold" aria-hidden /> : <X size={16} weight="bold" aria-hidden />}
                  <div>
                    {check.label}: <strong>{check.ok ? "yes" : "no"}</strong>
                    {check.detail && <p>{check.detail}</p>}
                    {technical && (
                      <p>
                        {check.kind} {check.id}
                      </p>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </div>
        </section>
      </div>
    </div>
  );
}
