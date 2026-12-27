import { useMemo, useState } from "react";
import { Heatmap } from "@/components/Charts";
import { SegmentedControl } from "@/components/ui/segmented-control";
import { money, modelRows, pct, type ModelRow, type Sweep } from "@/lib/data";
import { tree } from "@/lib/site";

type TabId = "accuracy" | "claims" | "cost" | "consistency";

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
    label: "Done right",
    headline: "Tries done right",
    note: "The task was done as asked, or correctly refused or reported as unfinished, and every check passed.",
    value: (r) => r.metRate,
    display: (r) => `${pct(r.expected_met, r.scored_runs)}% · ${r.expected_met}/${r.scored_runs}`,
    higherIsBetter: true,
  },
  {
    id: "claims",
    label: "False claims",
    headline: "Said “done” when it was not",
    note: "How many of a model’s “done” reports were false. Shorter is better.",
    value: (r) => r.false_completions,
    display: (r) => `${r.false_completions} of ${r.completion_claims}`,
    higherIsBetter: false,
  },
  {
    id: "cost",
    label: "Cost",
    headline: "Average cost per try",
    note: "Provider-billed cost reported by OpenRouter, averaged over every try. Shorter is cheaper.",
    value: (r) => r.costPerRun,
    display: (r) => money(r.costPerRun),
    higherIsBetter: false,
  },
  {
    id: "consistency",
    label: "Steady",
    headline: "Tasks that ended the same way every time",
    note: "The same model on the same task, tried three times, should not end differently.",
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
  const errors = all.reduce((n, r) => n + r.agent_errors, 0);

  return (
    <section id="results" aria-labelledby="results-title" className="section g">
      <div className="stitle">
        <h2 id="results-title">
          {all.length} models, {Object.keys(sweep.scenarios).length} tasks, {m.repeats} tries each.
        </h2>
        <p>
          Every number here is read from a result file in the repository when the site is built.{" "}
          <span>Click any value to see that model’s tries, then any try to see every step.</span>
        </p>
      </div>

      <div className="bench">
        <div className="bench-tabs">
          <SegmentedControl<TabId>
            size="sm"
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
        Measured {m.started_at.slice(0, 10)}: {m.models.length} models through OpenRouter, each task
        tried {m.repeats} times, graded by ClaimBench {m.claimbench_version}. We asked for temperature 0, the setting with the
        least chance in the answers. Claude Haiku 5.5, Claude Sonnet 5.5, GPT-6 Luna and GPT-6.2 Sol do not list that setting,
        so they most likely ignored it. {errors} tries hit an error at the model provider; they are
        recorded but not counted. Raw files: <a href={tree(`results/${sweep.name}`)}>results/{sweep.name}</a>.
      </p>

      <div className="heat-block">
        <h3>Every model on every task</h3>
        <p>Each column is a task, each number is tries done right out of {m.repeats}. Open a number to see those tries.</p>
        <Heatmap rows={all} scenarios={sweep.scenarios} repeats={m.repeats} />
      </div>
    </section>
  );
}
