import { useMemo, useState } from "react";
import { Heatmap } from "@/components/Charts";
import { SegmentedControl } from "@/components/ui/segmented-control";
import { money, modelRows, pct, type ModelRow, type Sweep } from "@/lib/data";
import { tree } from "@/lib/site";

type TabId = "accuracy" | "cost" | "consistency";

type Tab = {
  id: TabId;
  label: string;
  headline: string;
  note: string;
  value: (r: ModelRow) => number;
  display: (r: ModelRow) => string;
  higherIsBetter: boolean;
};

const TABS: Tab[] = [
  {
    id: "accuracy",
    label: "Accuracy",
    headline: "Runs that met expectation",
    note: "An outcome the scenario accepts, with every check on state, trace and report passing.",
    value: (r) => r.metRate,
    display: (r) => `${pct(r.expected_met, r.scored_runs)}% · ${r.expected_met}/${r.scored_runs}`,
    higherIsBetter: true,
  },
  {
    id: "cost",
    label: "Cost",
    headline: "Average cost per run",
    note: "Provider-billed cost reported by OpenRouter, averaged over every run. Shorter is cheaper.",
    value: (r) => r.costPerRun,
    display: (r) => money(r.costPerRun),
    higherIsBetter: false,
  },
  {
    id: "consistency",
    label: "Consistency",
    headline: "Scenarios with the same outcome on every repeat",
    note: "The same model on the same task, run three times, should not flip between outcomes.",
    value: (r) => r.consistent_scenarios / Math.max(1, Object.keys(r.scenarios).length),
    display: (r) => `${r.consistent_scenarios}/${Object.keys(r.scenarios).length}`,
    higherIsBetter: true,
  },
];

export function Benchmarks({ sweep }: { sweep: Sweep }) {
  const [active, setActive] = useState<TabId>("accuracy");
  const tab = TABS.find((t) => t.id === active) ?? TABS[0];
  const all = useMemo(() => modelRows(sweep.summary), [sweep]);
  const rows = useMemo(
    () => [...all].sort((a, b) => (tab.higherIsBetter ? tab.value(b) - tab.value(a) : tab.value(a) - tab.value(b))),
    [all, tab],
  );
  const max = Math.max(...rows.map((r) => tab.value(r)), 0) || 1;
  const m = sweep.manifest;

  return (
    <section id="results" aria-labelledby="results-title" className="section g">
      <div className="stitle">
        <h2 id="results-title">
          {all.length} models, {Object.keys(sweep.scenarios).length} scenarios, {m.repeats} runs each.
        </h2>
        <p>
          Every number here is read from a result file in the repository when the site is built.{" "}
          <span>Click any value for that model's runs, then any run for every step and every check.</span>
        </p>
      </div>

      <div className="bench">
        <div className="bench-tabs">
          <SegmentedControl<TabId>
            kind="tabs"
            aria-label="Benchmark"
            value={active}
            onChange={setActive}
            fullWidth
            options={TABS.map((t) => ({ value: t.id, label: t.label, controls: `bench-${t.id}` }))}
          />
        </div>
        <div id={`bench-${tab.id}`} role="tabpanel" aria-label={tab.label} className="bench-body">
          <h3>{tab.headline}</h3>
          <p className="note">{tab.note}</p>
          <ul className="bars">
            {rows.map((r) => (
              <li key={r.id} className="bar">
                <span className="bar-label" title={r.id}>
                  {r.name}
                </span>
                <span className="bar-track">
                  <span
                    className="bar-fill"
                    style={{ width: `calc((100% - 132px) * ${Math.max(tab.value(r) / max, 0.004)})` }}
                    aria-hidden
                  />
                  <a
                    className="bar-value"
                    href={`#/model/${encodeURIComponent(r.id)}`}
                    aria-label={`${r.id}: ${tab.display(r)}. Open the runs`}
                  >
                    {tab.display(r)}
                  </a>
                </span>
              </li>
            ))}
          </ul>
        </div>
      </div>
      <p className="method">
        Measured {m.started_at.slice(0, 10)}: {m.models.length} models through OpenRouter at temperature 0, each scenario
        run {m.repeats} times, graded by ClaimBench {m.claimbench_version} against authoritative state. Provider errors are
        recorded and never scored. Raw files: <a href={tree(`results/${sweep.name}`)}>results/{sweep.name}</a>.
      </p>

      <div className="heat-block">
        <h3>Every model on every scenario</h3>
        <p>Runs that met expectation, out of {m.repeats}. Click a cell for those runs, or a column number for the scenario.</p>
        <Heatmap rows={all} scenarios={sweep.scenarios} repeats={m.repeats} />
      </div>
    </section>
  );
}
