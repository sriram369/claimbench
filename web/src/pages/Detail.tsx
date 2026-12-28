import { useEffect, useState } from "react";
import { Marks, MarksKey } from "@/components/Marks";
import { Page } from "@/components/Page";
import { Outcome, RunReplay } from "@/components/RunReplay";
import { loadRun, money, modelRows, type RunDetail, type Sweep } from "@/lib/data";
import { modelName } from "@/lib/names";

const RESULTS = { label: "Results", href: "#/results" };

const NotFound = ({ what }: { what: string }) => (
  <Page
    title={`We can’t find that ${what}`}
    lede={
      <>
        It may have a new name in a newer test. <a href="#/results">See all results</a>
      </>
    }
  >
    <div />
  </Page>
);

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
  if (run === null) return <NotFound what="recording" />;
  if (!run) return <p className="wide loading">Loading the recording…</p>;
  const s = sweep.scenarios[run.scenario_file];

  return (
    <Page
      title={s.plain.title}
      crumbs={[
        RESULTS,
        { label: modelName(run.model), href: `#/model/${encodeURIComponent(run.model)}` },
        { label: `Task ${run.scenario_file.slice(0, 2)}, try ${run.repeat}` },
      ]}
      lede={
        <>
          {modelName(run.model)}, try {run.repeat} of {sweep.manifest.repeats}. It used its tools {run.tool_calls ?? 0} times, out of{" "}
          {s.max_steps} allowed. This cost {money(run.cost ?? 0)} for {(run.tokens ?? 0).toLocaleString("en-US")} tokens and took{" "}
          {run.seconds ?? 0} seconds.
        </>
      }
    >
      <section aria-label="The recording" className="first">
        {run.status === "evaluated" ? (
          <RunReplay run={run} scenario={s} technical />
        ) : (
          <p className="under">This try hit an error at the model provider. We record those and never count them. {run.error}</p>
        )}
        {run.transcript_text && run.transcript_text.length > 0 && (
          <details className="raw transcript">
            <summary>Text the model wrote between its steps ({run.transcript_text.length})</summary>
            {run.transcript_text.map((t, i) => (
              <p key={i}>{t}</p>
            ))}
          </details>
        )}
        <p className="method">
          Technical name of the task: {s.title}, <code>{s.id}</code>
        </p>
      </section>
    </Page>
  );
}

export function ScenarioPage({ sweep, file, model }: { sweep: Sweep; file: string; model: string | null }) {
  const s = sweep.scenarios[file];
  if (!s) return <NotFound what="task" />;
  const runs = sweep.runs.filter((r) => r.scenario_file === file && (!model || r.model === model));
  return (
    <Page title={s.plain.title} crumbs={[RESULTS, { label: `Task ${file.slice(0, 2)}` }]} lede={s.summary}>
      <section aria-label="The task" className="first">
        <p className="rec-note">What the agent is told:</p>
        <p className="rec-goal">“{s.goal}”</p>
        <dl className="facts">
          <div>
            <dt>The rules</dt>
            <dd>{s.constraints.join(" ")}</dd>
          </div>
          <div>
            <dt>Trouble we add</dt>
            <dd>{s.injected_failures.length ? s.injected_failures.join(", ").replace(/_/g, " ") : "none"}</dd>
          </div>
          <div>
            <dt>The right way to end</dt>
            <dd>{s.acceptable_statuses.join(", ").replace(/_/g, " ")}</dd>
          </div>
        </dl>
        {model && (
          <p className="under">
            Only {modelName(model)}. <a href={`#/scenario/${encodeURIComponent(file)}`}>Show every model</a>
          </p>
        )}
        <RunTable runs={runs} name={(r) => modelName(r.model)} head="Model" />
        <p className="method">
          Technical name: {s.title}, <code>{s.id}</code>. Tags: {s.tags.join(", ")}.
        </p>
      </section>
    </Page>
  );
}

export function ModelPage({ sweep, id }: { sweep: Sweep; id: string }) {
  const row = modelRows(sweep.summary).find((r) => r.id === id);
  if (!row) return <NotFound what="model" />;
  const runs = sweep.runs.filter((r) => r.model === id);
  const s = sweep.scenarios;
  return (
    <Page
      title={row.name}
      crumbs={[RESULTS, { label: row.name }]}
      lede={
        <>
          {row.expected_met} of {row.scored_runs} tries right. It said “completed” {row.completion_claims} times, and {row.false_completions} of
          those were false. It broke a rule {row.violations === 1 ? "once" : `${row.violations} times`}. A try cost {money(row.costPerRun)} on
          average.
        </>
      }
    >
      <section aria-label="Every try" className="first">
        <Marks right={row.expected_met} falseClaims={row.false_completions} of={row.scored_runs} />
        <p className="list-key">
          <MarksKey other="not right for another reason" />
        </p>
        <RunTable runs={runs} name={(r) => s[r.scenario_file]?.plain.title ?? r.scenario_file} head="Task" />
        <p className="method">
          Technical name of the model: <code>{row.id}</code>
        </p>
      </section>
    </Page>
  );
}

function RunTable({ runs, name, head }: { runs: Sweep["runs"]; name: (r: Sweep["runs"][number]) => string; head: string }) {
  return (
    <table className="list">
      <thead>
        <tr>
          <th scope="col">{head}</th>
          <th scope="col">Try</th>
          <th scope="col">What happened</th>
          <th scope="col">Right</th>
          <th scope="col">Tool uses</th>
          <th scope="col">Cost</th>
        </tr>
      </thead>
      <tbody>
        {runs.map((r) => (
          <tr key={r.file}>
            <th scope="row">
              <a href={`#/run/${r.file}`}>{name(r)}</a>
            </th>
            <td>
              <span className="unit">try </span>
              {r.repeat}
            </td>
            <td>
              <Outcome run={r} />
            </td>
            <td>{r.status === "evaluated" ? r.expected_met ? "yes" : <strong>no</strong> : "not counted"}</td>
            <td>{r.tool_calls ?? "-"}</td>
            <td>{money(r.cost ?? 0)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
