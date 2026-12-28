import { useEffect, useMemo, useRef, useState } from "react";
import { ArrowClockwise, ArrowRight } from "@phosphor-icons/react";
import { RunReplay } from "@/components/RunReplay";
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

  const recording = useRef<HTMLDivElement>(null);
  const replay = () => {
    setPlayKey((k) => k + 1);
    // The button is below the recording, so go back to where it starts.
    recording.current?.scrollIntoView({ block: "start" });
  };

  const preset =
    PRESETS.find((p) => p.scenario === pick.scenario && p.model === pick.model && p.repeat === pick.repeat)?.label ??
    "custom";

  return (
    <section id="demo" aria-label="Recordings" className="first">
      <div className="picker">
        <SegmentedControl
          aria-label="Examples"
          options={[...PRESETS.map((p) => p.label), ...(preset === "custom" ? ["custom"] : [])].map((value) => ({
            value,
            label: value === "custom" ? "Your pick" : value,
          }))}
          value={preset}
          onChange={(value) => {
            const p = PRESETS.find((item) => item.label === value);
            if (p) setPick(p);
          }}
          size="md"
          kind="tabs"
        />
        <div className="picker-selects">
          <label>
            <span>Task</span>
            <select value={pick.scenario} onChange={(e) => setPick({ ...pick, scenario: e.target.value })}>
              {files.map((f) => (
                <option key={f} value={f}>
                  {sweep.scenarios[f].plain.title}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span>Model</span>
            <select value={pick.model} onChange={(e) => setPick({ ...pick, model: e.target.value })}>
              {models.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span>Try</span>
            <select value={pick.repeat} onChange={(e) => setPick({ ...pick, repeat: e.target.value })}>
              {Array.from({ length: sweep.manifest.repeats }, (_, i) => String(i + 1)).map((r) => (
                <option key={r} value={r}>
                  {r} of {sweep.manifest.repeats}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      <div className="picked" ref={recording}>
        {error && <p className="muted">This recording is not available: {error}</p>}
        {run && run.status !== "evaluated" && (
          <p className="muted">This try hit an error at the model provider. We record those and never count them.</p>
        )}
        {run && run.status === "evaluated" && (
          <RunReplay key={`${file}-${playKey}`} run={run} scenario={sweep.scenarios[pick.scenario]} animate />
        )}
      </div>
      <div className="picked-bar">
        <button type="button" className="rec-play" onClick={replay}>
          <ArrowClockwise size={16} weight="bold" aria-hidden />
          Replay
        </button>
        <a className="more" href={`#/run/${file}`}>
          The same try with all raw data <ArrowRight size={14} aria-hidden />
        </a>
      </div>
    </section>
  );
}
