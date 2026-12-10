import { modelRows, pct, type Sweep } from "@/lib/data";

export function ModelStrip({ sweep }: { sweep: Sweep }) {
  const rows = modelRows(sweep.summary);
  return (
    <section aria-labelledby="models-title" className="strip g">
      <h2 id="models-title">
        Graded on these {rows.length} models, {sweep.manifest.repeats} runs per scenario, all through OpenRouter
      </h2>
      <ul>
        {rows.map((r) => (
          <li key={r.id}>
            <a href={`#/model/${encodeURIComponent(r.id)}`}>
              <span className="vendor">{r.vendor}</span>
              <span className="name">{r.name}</span>
              <span className="note">
                met {pct(r.expected_met, r.scored_runs)}% · {r.expected_met}/{r.scored_runs}
              </span>
              {r.agent_errors > 0 && (
                <span className="note">
                  +{r.agent_errors} provider {r.agent_errors === 1 ? "error" : "errors"}, not scored
                </span>
              )}
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}
