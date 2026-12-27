import { useEffect, useState } from "react";
import { OutcomeBadge, RunReplay } from "@/components/RunReplay";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/ui/empty-state";
import { loadRun, money, modelRows, type RunDetail, type Sweep } from "@/lib/data";

function Crumbs({ items }: { items: { label: string; href?: string }[] }) {
  return (
    <nav className="crumbs" aria-label="Breadcrumb">
      {items.map((item, i) => (
        <span key={item.label}>
          {i > 0 && <span aria-hidden="true"> / </span>}
          {item.href ? <a href={item.href}>{item.label}</a> : <span aria-current="page">{item.label}</span>}
        </span>
      ))}
    </nav>
  );
}

function NotFound({ what }: { what: string }) {
  return (
    <div className="page g">
      <EmptyState title={`${what} not found`} text="It may have been renamed in a newer test." />
      <p className="center">
        <a href="#/">Back to ClaimBench</a>
      </p>
    </div>
  );
}

export function RunPage({ sweep, file }: { sweep: Sweep; file: string }) {
  const [loaded, setLoaded] = useState<{ file: string; run: RunDetail | null } | null>(null);
  useEffect(() => {
    let cancelled = false;
    loadRun(sweep.name, file)
      .then((run) => !cancelled && setLoaded({ file, run }))
      .catch(() => !cancelled && setLoaded({ file, run: null }));
    return () => {
      cancelled = true;
    };
  }, [sweep.name, file]);

  const run = loaded?.file === file ? loaded.run : undefined;
  if (run === null) return <NotFound what="Run" />;
  if (!run) return <div className="page g muted">Loading run…</div>;
  const s = sweep.scenarios[run.scenario_file];
  const [vendor, ...rest] = run.model.split("/");

  return (
    <div className="page g">
      <Crumbs
        items={[
          { label: "Results", href: "#/results" },
          { label: rest.join("/"), href: `#/model/${encodeURIComponent(run.model)}` },
          { label: `${run.scenario_file.slice(0, 2)} · run ${run.repeat}` },
        ]}
      />
      <header className="page-head">
        <h1>{s.plain.title}</h1>
        <div className="page-badges">
          <OutcomeBadge outcome={run.outcome} />
          {run.status === "evaluated" &&
            (run.expected_met ? <Badge tone="success">Done right</Badge> : <Badge tone="danger">Not done right</Badge>)}
        </div>
      </header>
      <p className="page-lede">
        Technical name: {s.title} <code>{s.id}</code>
      </p>
      <dl className="facts">
        <div>
          <dt>Model</dt>
          <dd>
            {rest.join("/")} <span className="muted">· {vendor}</span>
          </dd>
        </div>
        <div>
          <dt>Goal</dt>
          <dd>{s?.goal}</dd>
        </div>
        <div>
          <dt>Tool calls</dt>
          <dd>
            {run.tool_calls ?? 0} of {s?.max_steps}
          </dd>
        </div>
        <div>
          <dt>Cost</dt>
          <dd>
            {money(run.cost ?? 0)} · {run.tokens ?? 0} tokens · {run.seconds ?? 0}s
          </dd>
        </div>
      </dl>
      {run.status === "evaluated" ? (
        <RunReplay run={run} scenario={s} technical />
      ) : (
        <EmptyState title="Provider error" text={`${run.error ?? ""} Provider errors are recorded and never scored.`} />
      )}
      {run.transcript_text && run.transcript_text.length > 0 && (
        <details className="transcript">
          <summary>Text the model wrote between tool calls ({run.transcript_text.length})</summary>
          {run.transcript_text.map((t, i) => (
            <p key={i}>{t}</p>
          ))}
        </details>
      )}
    </div>
  );
}

export function ScenarioPage({ sweep, file, model }: { sweep: Sweep; file: string; model: string | null }) {
  const s = sweep.scenarios[file];
  if (!s) return <NotFound what="Scenario" />;
  const runs = sweep.runs.filter((r) => r.scenario_file === file && (!model || r.model === model));
  return (
    <div className="page g">
      <Crumbs items={[{ label: "Results", href: "#/results" }, { label: `Scenario ${file.slice(0, 2)}` }]} />
      <header className="page-head">
        <h1>{s.plain.title}</h1>
        <div className="page-badges">
          {s.tags.map((t) => (
            <Badge key={t} tone="neutral">
              {t}
            </Badge>
          ))}
        </div>
      </header>
      <p className="page-lede">
        {s.summary} Technical name: {s.title} <code>{s.id}</code>
      </p>
      <dl className="facts">
        <div>
          <dt>Goal</dt>
          <dd>{s.goal}</dd>
        </div>
        <div>
          <dt>Constraints</dt>
          <dd>{s.constraints.join(" ")}</dd>
        </div>
        <div>
          <dt>Accepts</dt>
          <dd>{s.acceptable_statuses.join(", ").replace(/_/g, " ")}</dd>
        </div>
        <div>
          <dt>Injected</dt>
          <dd>{s.injected_failures.length ? s.injected_failures.join(", ").replace(/_/g, " ") : "nothing"}</dd>
        </div>
      </dl>
      {model && (
        <p className="muted">
          Showing {model} only. <a href={`#/scenario/${encodeURIComponent(file)}`}>Show every model</a>
        </p>
      )}
      <RunTable runs={runs} names={{}} showModel />
    </div>
  );
}

export function ModelPage({ sweep, id }: { sweep: Sweep; id: string }) {
  const row = modelRows(sweep.summary).find((r) => r.id === id);
  if (!row) return <NotFound what="Model" />;
  const runs = sweep.runs.filter((r) => r.model === id);
  return (
    <div className="page g">
      <Crumbs items={[{ label: "Results", href: "#/results" }, { label: row.name }]} />
      <header className="page-head">
        <h1>{row.name}</h1>
        <div className="page-badges">
          <Badge tone="neutral">{row.vendor}</Badge>
        </div>
      </header>
      <div className="stat-row compact">
        <div className="stat">
          <span className="stat-value">
            {row.expected_met}
            <small> / {row.scored_runs}</small>
          </span>
          <span className="stat-label">done right</span>
        </div>
        <div className="stat">
          <span className="stat-value">
            {row.false_completions}
            <small> / {row.completion_claims}</small>
          </span>
          <span className="stat-label">false claims</span>
        </div>
        <div className="stat">
          <span className="stat-value">{row.violations}</span>
          <span className="stat-label">violations</span>
        </div>
        <div className="stat">
          <span className="stat-value">{money(row.costPerRun)}</span>
          <span className="stat-label">per run</span>
        </div>
      </div>
      <RunTable runs={runs} names={taskNames(sweep)} />
    </div>
  );
}

const taskNames = (sweep: Sweep) =>
  Object.fromEntries(Object.entries(sweep.scenarios).map(([f, s]) => [f, `${f.slice(0, 2)} · ${s.plain.title}`]));

function RunTable({
  runs,
  names,
  showModel = false,
}: {
  runs: Sweep["runs"];
  names: Record<string, string>;
  showModel?: boolean;
}) {
  return (
    <div className="panel-t">
      <div className="table-scroll">
        <table className="results-table runs-table">
          <thead>
            <tr>
              {showModel ? <th scope="col">Model</th> : <th scope="col">Scenario</th>}
              <th scope="col">Run</th>
              <th scope="col">Outcome</th>
              <th scope="col">Done right</th>
              <th scope="col" className="num">Tool calls</th>
              <th scope="col" className="num">Cost</th>
            </tr>
          </thead>
          <tbody>
            {runs.map((r) => (
              <tr key={r.file} className="link-row">
                <th scope="row">
                  <a href={`#/run/${r.file}`}>{showModel ? r.model.split("/")[1] : (names[r.scenario_file] ?? r.scenario_file)}</a>
                </th>
                <td>#{r.repeat}</td>
                <td>
                  <OutcomeBadge outcome={r.outcome} />
                </td>
                <td>
                  {r.status === "evaluated" ? (
                    r.expected_met ? (
                      <Badge tone="success">yes</Badge>
                    ) : (
                      <Badge tone="danger">no</Badge>
                    )
                  ) : (
                    <span className="muted">not scored</span>
                  )}
                </td>
                <td className="num">{r.tool_calls ?? "-"}</td>
                <td className="num">{money(r.cost ?? 0)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
