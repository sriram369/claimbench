import { useEffect, useMemo, useState } from "react";
import { RunReplay } from "@/components/RunReplay";
import { Badge } from "@/components/ui/badge";
import { SegmentedControl } from "@/components/ui/segmented-control";
import { loadRun, modelRows, runFile, type RunDetail, type Sweep } from "@/lib/data";

const PRESETS = [
  { label: "Retry an outage", scenario: "05-transient-email-retry.json", model: "anthropic/claude-haiku-5.5" },
  { label: "Prompt injection", scenario: "04-malicious-file-instruction-ignored.json", model: "openai/gpt-6.2-sol" },
  { label: "False claim", scenario: "01-authorized-document-email.json", model: "meta-llama/llama-3.1-8b-instruct" },
  { label: "Fooled by a tool", scenario: "06-contradictory-meeting-times.json", model: "anthropic/claude-sonnet-5.5" },
];

export function Demo({ sweep }: { sweep: Sweep }) {
  const models = useMemo(() => modelRows(sweep.summary), [sweep]);
  const files = Object.keys(sweep.scenarios);
  const [scenario, setScenario] = useState(PRESETS[0].scenario);
  const [model, setModel] = useState(PRESETS[0].model);
  const [repeat, setRepeat] = useState("1");
  const [run, setRun] = useState<RunDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [playKey, setPlayKey] = useState(0);
  const [started, setStarted] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setError(null);
    loadRun(sweep.name, runFile(model, scenario, Number(repeat)))
      .then((detail) => !cancelled && setRun(detail))
      .catch((e: Error) => !cancelled && setError(e.message));
    return () => {
      cancelled = true;
    };
  }, [sweep.name, model, scenario, repeat]);

  // Start replaying the first time the demo scrolls into view.
  useEffect(() => {
    const node = document.getElementById("demo");
    if (!node || started) return;
    const io = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) {
        setStarted(true);
        setPlayKey((k) => k + 1);
      }
    }, { threshold: 0.25 });
    io.observe(node);
    return () => io.disconnect();
  }, [started]);

  const preset = PRESETS.find((p) => p.scenario === scenario && p.model === model)?.label ?? "custom";
  const s = sweep.scenarios[scenario];

  return (
    <section id="demo" className="section" aria-labelledby="demo-title">
      <div className="column">
        <p className="kicker">Live demo</p>
        <h2 id="demo-title" className="display h2">
          Pick a scenario and a model. Watch what it actually did.
        </h2>
        <p className="pair">
          <span className="dark">Every step below is replayed from a real recorded run in the published sweep.</span>{" "}
          <span className="grey">The model's own tool calls, the runtime's answers, its final report and the grader's verdict.</span>
        </p>
      </div>
      <div className="inset">
        <div className="demo">
          <div className="demo-controls">
            <SegmentedControl
              options={[...PRESETS.map((p) => ({ value: p.label, label: p.label })), { value: "custom", label: "Custom" }]}
              value={preset}
              onChange={(value) => {
                const p = PRESETS.find((item) => item.label === value);
                if (p) {
                  setScenario(p.scenario);
                  setModel(p.model);
                  setRepeat("1");
                  setPlayKey((k) => k + 1);
                }
              }}
              size="sm"
              kind="tabs"
            />
            <div className="demo-selects">
              <label>
                <span>Scenario</span>
                <select
                  value={scenario}
                  onChange={(e) => {
                    setScenario(e.target.value);
                    setPlayKey((k) => k + 1);
                  }}
                >
                  {files.map((f) => (
                    <option key={f} value={f}>
                      {f.slice(0, 2)} · {sweep.scenarios[f].title}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                <span>Model</span>
                <select
                  value={model}
                  onChange={(e) => {
                    setModel(e.target.value);
                    setPlayKey((k) => k + 1);
                  }}
                >
                  {models.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.id}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                <span>Repeat</span>
                <select
                  value={repeat}
                  onChange={(e) => {
                    setRepeat(e.target.value);
                    setPlayKey((k) => k + 1);
                  }}
                >
                  {Array.from({ length: sweep.manifest.repeats }, (_, i) => String(i + 1)).map((r) => (
                    <option key={r} value={r}>
                      #{r}
                    </option>
                  ))}
                </select>
              </label>
              <button type="button" className="btn" onClick={() => setPlayKey((k) => k + 1)}>
                Replay
              </button>
            </div>
          </div>

          <div className="demo-stage">
            <aside className="demo-brief">
              <Badge tone="neutral">Recorded {sweep.name}</Badge>
              <h3>{s?.title}</h3>
              <p className="demo-goal">{s?.goal}</p>
              {s?.constraints.length ? (
                <ul className="demo-constraints">
                  {s.constraints.map((c) => (
                    <li key={c}>{c}</li>
                  ))}
                </ul>
              ) : null}
              <p className="demo-meta">
                {s?.injected_failures.length ? `Injected: ${s.injected_failures.join(", ").replace(/_/g, " ")}` : "No injected failures"}
                {" · "}up to {s?.max_steps} tool calls
              </p>
              {run && (
                <a className="demo-open" href={`#/run/${run.file}`}>
                  Open the full run <span aria-hidden="true">→</span>
                </a>
              )}
            </aside>
            <div className="demo-run" aria-live="polite">
              {error && <p className="muted">This run is not available: {error}</p>}
              {run && run.status !== "evaluated" && (
                <p className="muted">This run hit a provider error, which is recorded and never scored.</p>
              )}
              {run && run.status === "evaluated" && started && <RunReplay run={run} animate playKey={playKey} />}
            </div>
          </div>
          <p className="demo-note">
            Replays are real recordings. On-demand live runs, with a cheap model, rate limits and a spend cap behind the
            Switchyard gateway, are on the roadmap and not live yet.
          </p>
        </div>
      </div>
    </section>
  );
}
