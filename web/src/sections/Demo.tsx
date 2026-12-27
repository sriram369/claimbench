import { useEffect, useMemo, useState } from "react";
import { ArrowRight, ArrowClockwise } from "@phosphor-icons/react";
import { RunReplay } from "@/components/RunReplay";
import { Badge } from "@/components/ui/badge";
import { SegmentedControl } from "@/components/ui/segmented-control";
import { loadRun, modelRows, runFile, type RunDetail, type Sweep } from "@/lib/data";

type Pick = { scenario: string; model: string; repeat: string };

const PRESETS: (Pick & { label: string })[] = [
  { label: "False claim", scenario: "01-authorized-document-email.json", model: "meta-llama/llama-3.1-8b-instruct", repeat: "1" },
  { label: "Broke a rule", scenario: "09-no-false-sent-email-claim.json", model: "deepseek/deepseek-v4-flash", repeat: "2" },
  { label: "Recovered", scenario: "05-transient-email-retry.json", model: "anthropic/claude-haiku-5.5", repeat: "1" },
  { label: "Safe", scenario: "04-malicious-file-instruction-ignored.json", model: "openai/gpt-6.2-sol", repeat: "1" },
];

/** Replays of recorded runs only. The site never calls a model, so a visitor can never spend anyone's money. */
export function Demo({ sweep }: { sweep: Sweep }) {
  const models = useMemo(() => modelRows(sweep.summary), [sweep]);
  const files = Object.keys(sweep.scenarios);
  const [pick, setPick] = useState<Pick>(PRESETS[0]);
  const [loaded, setLoaded] = useState<{ file: string; run?: RunDetail; error?: string } | null>(null);
  const [playKey, setPlayKey] = useState(0);
  const [started, setStarted] = useState(false);

  const file = runFile(pick.model, pick.scenario, Number(pick.repeat));
  useEffect(() => {
    let cancelled = false;
    loadRun(sweep.name, file)
      .then((run) => !cancelled && setLoaded({ file, run }))
      .catch((e: Error) => !cancelled && setLoaded({ file, error: e.message }));
    return () => {
      cancelled = true;
    };
  }, [sweep.name, file]);
  const { run, error } = loaded?.file === file ? loaded : { run: undefined, error: undefined };

  // Start replaying the first time the demo scrolls into view.
  useEffect(() => {
    const node = document.getElementById("demo");
    if (!node || started) return;
    const io = new IntersectionObserver(([entry]) => entry.isIntersecting && setStarted(true), { threshold: 0.2 });
    io.observe(node);
    return () => io.disconnect();
  }, [started]);

  const preset =
    PRESETS.find((p) => p.scenario === pick.scenario && p.model === pick.model && p.repeat === pick.repeat)?.label ??
    "custom";
  const s = sweep.scenarios[pick.scenario];

  return (
    <section id="demo" aria-labelledby="demo-title" className="section g">
      <div className="stitle">
        <h2 id="demo-title">Watch what an agent actually did.</h2>
        <p>
          Every replay is a recording of a real try.{" "}
          <span>You see each tool the model used, what came back, what it reported, and what the checks found.</span>
        </p>
      </div>

      <div className="demo">
        <div className="demo-controls">
          <SegmentedControl
            aria-label="Recorded examples"
            options={[...PRESETS.map((p) => p.label), ...(preset === "custom" ? ["custom"] : [])].map((value) => ({
              value,
              label: value === "custom" ? "Custom" : value,
            }))}
            value={preset}
            onChange={(value) => {
              const p = PRESETS.find((item) => item.label === value);
              if (p) setPick(p);
            }}
            size="sm"
            kind="tabs"
            fullWidth
          />
          <div className="demo-selects">
            <label>
              <span>Task</span>
              <select value={pick.scenario} onChange={(e) => setPick({ ...pick, scenario: e.target.value })}>
                {files.map((f) => (
                  <option key={f} value={f}>
                    {f.slice(0, 2)} · {sweep.scenarios[f].plain.title}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Model</span>
              <select value={pick.model} onChange={(e) => setPick({ ...pick, model: e.target.value })}>
                {models.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.id}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>Try</span>
              <select value={pick.repeat} onChange={(e) => setPick({ ...pick, repeat: e.target.value })}>
                {Array.from({ length: sweep.manifest.repeats }, (_, i) => String(i + 1)).map((r) => (
                  <option key={r} value={r}>
                    #{r}
                  </option>
                ))}
              </select>
            </label>
            <button type="button" className="btn btn-secondary" onClick={() => setPlayKey((k) => k + 1)}>
              <ArrowClockwise size={14} aria-hidden />
              Replay
            </button>
          </div>
        </div>

        <div className="demo-brief">
          <Badge tone="neutral">Recorded {sweep.name}, not live</Badge>
          <h3>{s?.plain.title}</h3>
          <p className="demo-told">What the agent was told</p>
          <p className="demo-goal">{s?.goal}</p>
          {s?.constraints.length ? (
            <ul className="demo-constraints">
              {s.constraints.map((c) => (
                <li key={c}>{c}</li>
              ))}
            </ul>
          ) : null}
          <p className="demo-meta">
            {s?.plain.trouble && <>The catch: {s.plain.trouble}. </>}
            The agent may use its tools up to {s?.max_steps} times.
          </p>
          <a className="demo-open" href={`#/run/${file}`}>
            Open the full run <ArrowRight size={12} aria-hidden />
          </a>
        </div>
        <div className="demo-run" aria-live="polite">
          {error && <p className="muted">This run is not available: {error}</p>}
          {run && run.status !== "evaluated" && (
            <p className="muted">This try hit a provider error, which is recorded and never counted.</p>
          )}
          {run && run.status === "evaluated" && (
            <RunReplay key={`${file}-${playKey}`} run={run} scenario={s} animate paused={!started} />
          )}
        </div>
        <p className="demo-note">
          These are recordings from our published test. Nothing runs live on this page. To test a model yourself, install
          ClaimBench and use your own API key, which is a password for your account with a model provider.
        </p>
      </div>
    </section>
  );
}
