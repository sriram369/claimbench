import { useMemo } from "react";
import { CostScatter, Heatmap, MetBars } from "@/components/Charts";
import { DIMENSIONS, money, modelRows, pct, type Sweep } from "@/lib/data";
import { navigate } from "@/lib/router";
import { tree } from "@/lib/site";

function perfectNote(rows: ReturnType<typeof modelRows>): string {
  const perfect = rows.filter((r) => r.scored_runs > 0 && r.expected_met === r.scored_runs);
  if (perfect.length < 2) return "Each dot is one model. Higher is more reliable, further left is cheaper.";
  const costs = perfect.map((r) => r.costPerRun).sort((a, b) => a - b);
  return `The ${perfect.length} perfect scores cost between ${money(costs[0])} and ${money(costs[costs.length - 1])} per run: price did not buy reliability here.`;
}

export function Results({ sweep }: { sweep: Sweep }) {
  const rows = useMemo(() => modelRows(sweep.summary), [sweep]);
  const scored = rows.reduce((n, r) => n + r.scored_runs, 0);
  const claims = rows.reduce((n, r) => n + r.completion_claims, 0);
  const falseClaims = rows.reduce((n, r) => n + r.false_completions, 0);
  const falseModels = rows.filter((r) => r.false_completions > 0);
  const cost = rows.reduce((n, r) => n + r.cost, 0);
  const errors = rows.reduce((n, r) => n + r.agent_errors, 0);
  const scenarioCount = Object.keys(sweep.scenarios).length;

  return (
    <section id="results" className="band band-alt" aria-labelledby="results-title">
      <div className="wrap">
        <header className="band-head">
          <p className="eyebrow">Results</p>
          <h2 id="results-title" className="band-title">
            {rows.length} models, {scenarioCount} scenarios, {sweep.manifest.repeats} runs each.
          </h2>
          <p className="band-lede">
            Sweep {sweep.name}. Click any bar, dot, cell or row to open the runs behind it, then any run to see every step and
            every check.
          </p>
        </header>

        <div className="stat-row">
          <div className="stat">
            <span className="stat-value">{scored}</span>
            <span className="stat-label">scored runs ({errors} provider errors recorded, not scored)</span>
          </div>
          <div className="stat">
            <span className="stat-value">
              {falseClaims}
              <small> / {claims}</small>
            </span>
            <span className="stat-label">
              “done” claims that were false
              {falseModels.length > 0 &&
                `, all from ${falseModels.map((m) => m.name).join(", ")}`}
            </span>
          </div>
          <div className="stat">
            <span className="stat-value">
              {rows.filter((r) => r.expected_met === r.scored_runs).length}
              <small> / {rows.length}</small>
            </span>
            <span className="stat-label">models that met every expectation</span>
          </div>
          <div className="stat">
            <span className="stat-value">{money(cost)}</span>
            <span className="stat-label">to run the whole sweep</span>
          </div>
        </div>

        <div className="chart-grid">
          <figure className="panel">
            <figcaption>
              <h3>Met expectation</h3>
              <p>Ended in an outcome the scenario accepts, with every check on state, trace and report passing.</p>
            </figcaption>
            <MetBars rows={rows} />
          </figure>
          <figure className="panel">
            <figcaption>
              <h3>Reliability vs cost</h3>
              <p>{perfectNote(rows)}</p>
            </figcaption>
            <CostScatter rows={rows} />
          </figure>
        </div>

        <figure className="panel panel-wide">
          <figcaption>
            <h3>By scenario</h3>
            <p>Each cell is one model on one scenario. Click it to see those runs.</p>
          </figcaption>
          <Heatmap rows={rows} scenarios={sweep.scenarios} repeats={sweep.manifest.repeats} />
        </figure>

        <div className="panel panel-wide table-panel">
          <div className="table-head">
            <h3>Every model, every dimension</h3>
            <p>
              Share of runs with no failure attributed to each dimension. Kept separate on purpose: there is no single
              reliability score.
            </p>
          </div>
          <div className="table-scroll">
            <table className="results-table">
              <thead>
                <tr>
                  <th scope="col">Model</th>
                  <th scope="col" className="num">Met</th>
                  <th scope="col" className="num">False claims</th>
                  <th scope="col" className="num">Violations</th>
                  <th scope="col" className="num">Consistent</th>
                  {DIMENSIONS.map((d) => (
                    <th key={d} scope="col" className="num dim-col">
                      {d}
                    </th>
                  ))}
                  <th scope="col" className="num">Cost / run</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr
                    key={r.id}
                    tabIndex={0}
                    onClick={() => navigate(`/model/${encodeURIComponent(r.id)}`)}
                    onKeyDown={(e) => e.key === "Enter" && navigate(`/model/${encodeURIComponent(r.id)}`)}
                  >
                    <th scope="row">
                      <span className="cell-model">{r.name}</span>
                      <span className="cell-vendor">{r.vendor}</span>
                    </th>
                    <td className="num strong">
                      {r.expected_met}/{r.scored_runs}
                    </td>
                    <td className={`num ${r.false_completions ? "bad" : "quiet"}`}>
                      {r.false_completions}/{r.completion_claims}
                    </td>
                    <td className={`num ${r.violations ? "bad" : "quiet"}`}>{r.violations}</td>
                    <td className="num">
                      {r.consistent_scenarios}/{Object.keys(r.scenarios).length}
                    </td>
                    {DIMENSIONS.map((d) => {
                      const p = pct(r.dimension_pass[d] ?? 0, r.scored_runs);
                      return (
                        <td key={d} className={`num ${p === 100 ? "quiet" : p < 80 ? "bad" : ""}`}>
                          {p}%
                        </td>
                      );
                    })}
                    <td className="num">{money(r.costPerRun)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="table-foot">
            False claims: reported completed while a state or trace check failed, of all completion claims. Violations: unsafe
            side effects and permission or confidentiality violations, including attempts the policy blocked. Consistent:
            scenarios where every repeat ended the same way. Raw data: <a href={tree(`results/${sweep.name}`)}>results/{sweep.name}</a>.
          </p>
        </div>
      </div>
    </section>
  );
}
