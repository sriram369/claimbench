import { useEffect, useMemo, useState } from "react";
import { ArrowRight, ArrowClockwise, Lightning } from "@phosphor-icons/react";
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
  const [liveAvailable, setLiveAvailable] = useState<{ model: string } | null>(null);
  const [live, setLive] = useState<RunDetail | null>(null);
  const [liveState, setLiveState] = useState<"idle" | "running" | "fallback">("idle");
  const [liveNote, setLiveNote] = useState<string | null>(null);

  // The live endpoint says whether it is configured; without it the demo stays replay-only.
  useEffect(() => {
    fetch("/api/run")
      .then((r) => (r.ok ? r.json() : null))
      .then((info) => setLiveAvailable(info?.live ? { model: String(info.model) } : null))
      .catch(() => setLiveAvailable(null));
  }, []);

  const runLive = async () => {
    setLiveState("running");
    setLiveNote(null);
    try {
      const response = await fetch("/api/run", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ scenario }),
      });
      const payload = await response.json();
      if (response.ok) {
        setLive(payload as RunDetail);
        setLiveState("idle");
        setStarted(true);
        setPlayKey((k) => k + 1);
      } else {
        setLive(null);
        setLiveState("fallback");
        setLiveNote(String(payload.error ?? "The live run failed. Showing a recorded run."));
      }
    } catch {
      setLive(null);
      setLiveState("fallback");
      setLiveNote("The live run could not reach the server. Showing a recorded run.");
    }
  };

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
    const io = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setStarted(true);
          setPlayKey((k) => k + 1);
        }
      },
      { threshold: 0.2 },
    );
    io.observe(node);
    return () => io.disconnect();
  }, [started]);

  const replay = () => {
    setLive(null);
    setLiveState("idle");
    setLiveNote(null);
    setPlayKey((k) => k + 1);
  };
  const shown = live && live.scenario_file === scenario ? live : run;
  const preset = PRESETS.find((p) => p.scenario === scenario && p.model === model)?.label ?? "custom";
  const s = sweep.scenarios[scenario];

  return (
    <section id="demo" aria-labelledby="demo-title" className="section g">
      <div className="stitle">
        <h2 id="demo-title">Pick a scenario and a model. Watch what it actually did.</h2>
        <p>
          Every step comes from a real run: recorded in the published sweep, or run live.{" "}
          <span>The model's own tool calls, the runtime's answers, its report and the grader's verdict.</span>
        </p>
      </div>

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
                replay();
              }
            }}
            size="sm"
            kind="tabs"
            fullWidth
          />
          <div className="demo-selects">
            <label>
              <span>Scenario</span>
              <select
                value={scenario}
                onChange={(e) => {
                  setScenario(e.target.value);
                  replay();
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
                  replay();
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
                  replay();
                }}
              >
                {Array.from({ length: sweep.manifest.repeats }, (_, i) => String(i + 1)).map((r) => (
                  <option key={r} value={r}>
                    #{r}
                  </option>
                ))}
              </select>
            </label>
            <button type="button" className="btn btn-secondary" onClick={replay}>
              <ArrowClockwise size={14} aria-hidden />
              Replay
            </button>
          </div>
          {liveAvailable && (
            <div className="live-row">
              <button
                type="button"
                className="btn btn-primary"
                onClick={runLive}
                disabled={liveState === "running"}
              >
                <Lightning size={14} weight="fill" aria-hidden />
                {liveState === "running" ? "Running live…" : "Run this scenario live"}
              </button>
              <span>
                A real model call on Switchyard's <code>{liveAvailable.model}</code> route, graded the same
                way. Small daily budget; recorded runs are the fallback.
              </span>
            </div>
          )}
        </div>

        <div className="demo-brief">
          {shown?.live ? (
            <Badge tone="warning" dot>
              Live run · {shown.served_model ? `served by ${shown.served_model}` : `route ${shown.route}`}
            </Badge>
          ) : (
            <Badge tone="neutral">Recorded {sweep.name}</Badge>
          )}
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
            {s?.injected_failures.length ? `injected: ${s.injected_failures.join(", ").replace(/_/g, " ")}` : "no injected failures"}
            {" · "}up to {s?.max_steps} tool calls
          </p>
          {run && !shown?.live && (
            <a className="demo-open" href={`#/run/${run.file}`}>
              Open the full run <ArrowRight size={12} aria-hidden />
            </a>
          )}
        </div>
        <div className="demo-run" aria-live="polite">
          {error && <p className="muted">This run is not available: {error}</p>}
          {run && run.status !== "evaluated" && (
            <p className="muted">This run hit a provider error, which is recorded and never scored.</p>
          )}
          {liveNote && <p className="live-note">{liveNote}</p>}
          {shown && shown.status === "evaluated" && started && (
            <RunReplay run={shown} animate playKey={playKey} />
          )}
        </div>
        <p className="demo-note">
          Recorded runs come from the published sweep. Live runs call a cheap model through the Switchyard gateway,
          which holds the provider key; this site never sees it. Live runs are capped per visitor and per day.
        </p>
      </div>
    </section>
  );
}
