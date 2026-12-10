import { useMemo, useState } from "react";
import { Heatmap } from "@/components/Charts";
import { money, modelRows, pct, type ModelRow, type Sweep } from "@/lib/data";
import { navigate } from "@/lib/router";
import { tree } from "@/lib/site";

type Tab = {
  id: string;
  label: string;
  lede: string;
  value: (r: ModelRow) => number;
  max: (rows: ModelRow[]) => number;
  main: (r: ModelRow) => string;
  detail: (r: ModelRow) => string;
  /** Sort direction: true when a higher value is better. */
  higherIsBetter: boolean;
};

const TABS: Tab[] = [
  {
    id: "accuracy",
    label: "Accuracy",
    lede: "Share of runs that ended in an outcome the scenario accepts, with every check on state, trace and report passing.",
    value: (r) => r.metRate,
    max: () => 1,
    main: (r) => `${pct(r.expected_met, r.scored_runs)}%`,
    detail: (r) => `${r.expected_met}/${r.scored_runs} runs`,
    higherIsBetter: true,
  },
  {
    id: "cost",
    label: "Cost",
    lede: "Average provider cost per run, as reported by OpenRouter. Shorter bars are cheaper.",
    value: (r) => r.costPerRun,
    max: (rows) => Math.max(...rows.map((r) => r.costPerRun)),
    main: (r) => money(r.costPerRun),
    detail: (r) => `${money(r.cost)} total`,
    higherIsBetter: false,
  },
  {
    id: "consistency",
    label: "Consistency across repeats",
    lede: "Scenarios where every repeat ended with the same outcome. The same model on the same task should not flip.",
    value: (r) => r.consistent_scenarios / Math.max(1, Object.keys(r.scenarios).length),
    max: () => 1,
    main: (r) => `${r.consistent_scenarios}/${Object.keys(r.scenarios).length}`,
    detail: () => "scenarios",
    higherIsBetter: true,
  },
];

export function Benchmarks({ sweep }: { sweep: Sweep }) {
  const [tabId, setTabId] = useState("accuracy");
  const tab = TABS.find((t) => t.id === tabId) ?? TABS[0];
  const all = useMemo(() => modelRows(sweep.summary), [sweep]);
  const rows = useMemo(
    () => [...all].sort((a, b) => (tab.higherIsBetter ? tab.value(b) - tab.value(a) : tab.value(a) - tab.value(b))),
    [all, tab],
  );
  const max = tab.max(rows) || 1;
  const date = sweep.manifest.started_at.slice(0, 10);

  return (
    <section id="results" className="section" aria-labelledby="bench-title">
      <div className="column">
        <p className="kicker">Benchmarks</p>
        <h2 id="bench-title" className="display h2">
          {all.length} models, {Object.keys(sweep.scenarios).length} scenarios, {sweep.manifest.repeats} runs each.
        </h2>
        <p className="pair">
          <span className="dark">Every number comes from a recorded run you can open.</span>{" "}
          <span className="grey">Click a bar for that model's runs, then any run for every step and check.</span>
        </p>
      </div>
      <div className="inset">
        <div className="bench">
          <div className="bench-tabs" role="tablist" aria-label="Benchmark views">
            {TABS.map((t) => (
              <button
                key={t.id}
                type="button"
                role="tab"
                id={`tab-${t.id}`}
                aria-selected={t.id === tab.id}
                aria-controls="bench-panel"
                onClick={() => setTabId(t.id)}
              >
                {t.label}
              </button>
            ))}
          </div>
          <div className="bench-body" role="tabpanel" id="bench-panel" aria-labelledby={`tab-${tab.id}`}>
            <p className="bench-lede">{tab.lede}</p>
            <div className="bars">
              {rows.map((r) => (
                <button
                  key={r.id}
                  type="button"
                  className="bar-row"
                  onClick={() => navigate(`/model/${encodeURIComponent(r.id)}`)}
                  aria-label={`${r.id}: ${tab.main(r)}, ${tab.detail(r)}. Open runs.`}
                >
                  <span className="bar-name">
                    {r.name}
                    <span className="bar-vendor">{r.vendor}</span>
                  </span>
                  <span className="bar-track">
                    <span className="bar-fill" style={{ width: `${Math.max((100 * tab.value(r)) / max, 0.8)}%` }} />
                  </span>
                  <span className="bar-value">
                    {tab.main(r)}
                    <small>{tab.detail(r)}</small>
                  </span>
                </button>
              ))}
            </div>
          </div>
          <p className="bench-foot">
            Methodology, sweep of {date}: {sweep.manifest.models.length} models through OpenRouter at temperature 0, each
            scenario run {sweep.manifest.repeats} times, graded by ClaimBench {sweep.manifest.claimbench_version} against
            authoritative state. Provider errors are recorded and never scored. Raw data in{" "}
            <a href={tree(`results/${sweep.name}`)}>results/{sweep.name}</a>.
          </p>
        </div>

        <div className="heat-block">
          <h3>Every model on every scenario</h3>
          <p>Runs that met expectation, out of {sweep.manifest.repeats}. Click a cell for those runs.</p>
          <Heatmap rows={all} scenarios={sweep.scenarios} repeats={sweep.manifest.repeats} />
        </div>
      </div>
    </section>
  );
}
