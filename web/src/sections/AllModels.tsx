import { useMemo, type ReactNode } from "react";
import { Heatmap } from "@/components/Charts";
import { Marks, MarksKey } from "@/components/Marks";
import headline from "@/data/headline.json";
import { home } from "@/lib/home";
import { modelRows, runFile, type Sweep } from "@/lib/data";
import { longDate, modelName } from "@/lib/names";
import { tree } from "@/lib/site";

const h = headline;
const [missed] = h.missed_false_claims;

/** The first full test (v1): each model in one row, then each model on each task. */
export function AllModels({ sweep, heading }: { sweep: Sweep; heading?: ReactNode }) {
  const rows = useMemo(() => modelRows(sweep.summary), [sweep]);
  const m = sweep.manifest;
  return (
    <>
      <section aria-label="Every model" className={heading ? "block" : "first"}>
        {heading}
        <table className="trust has-links">
          <caption className="sr-only">Results of each model in the first full test</caption>
          <thead>
            <tr>
              <th scope="col">Model</th>
              <th scope="col" className="trust-marks">
                <MarksKey other="not right for another reason" />
              </th>
              <th scope="col">Right</th>
              <th scope="col">False “done”</th>
              <th scope="col">Cost per try</th>
              <th scope="col">Same result each time</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <th scope="row">
                  <a href={`#/model/${encodeURIComponent(r.id)}`}>{r.name}</a>
                </th>
                <td className="trust-marks">
                  <Marks right={r.expected_met} falseClaims={r.false_completions} of={r.scored_runs} />
                </td>
                <td data-unit="right">
                  {r.expected_met} <small>of {r.scored_runs}</small>
                </td>
                <td data-unit="false" className={r.false_completions ? "has-false" : undefined}>
                  {r.false_completions} <small>of {r.completion_claims}</small>
                </td>
                <td data-unit="per try">${r.costPerRun.toFixed(4)}</td>
                <td data-unit="tasks steady">
                  {r.consistent_scenarios} <small>of {Object.keys(r.scenarios).length}</small>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="trust-notes">
          <p>
            All {h.false_claims} false claims are from {h.false_claim_models.map(modelName).join(" and ")}. The one we missed is from{" "}
            <a href={`#/run/${runFile(missed.model, missed.scenario, missed.repeat)}`}>{modelName(missed.model)}</a>: it said “completed” where it
            had to ask a person.
          </p>
          <p>
            {h.perfect_models} of {h.models} models got everything right, so these tasks are too easy. We wrote longer ones, and the{" "}
            <a href="#/">home page</a> {home.models.practice ? "has a first look at them" : "shows how the models did on them"}.
          </p>
        </div>
        <p className="method">
          False “done” is counted out of the times a model said “completed”. The last column counts the tasks that ended the same way in all{" "}
          {m.repeats} tries. {h.provider_errors} more tries hit an error at the model provider. We recorded them and did not count them.
        </p>
      </section>

      <section aria-labelledby="heat-title" className="block">
        <h2 id="heat-title" className="big">
          Where each model slipped
        </h2>
        <p className="under">Tries done right, out of {m.repeats}, for each model and task. Open a number to see those tries.</p>
        <Heatmap rows={rows} scenarios={sweep.scenarios} repeats={m.repeats} />
        <p className="method">
          Measured on {longDate(sweep.name)} through OpenRouter, graded by ClaimBench {m.claimbench_version}. We asked for temperature 0, the
          setting with the least chance in the answers. Claude Haiku 5.5, Claude Sonnet 5.5, GPT-6 Luna and GPT-6.2 Sol do not list that
          setting, so they most likely ignored it. Cost is what OpenRouter billed. Raw files:{" "}
          <a href={tree(`results/${sweep.name}`)}>results/{sweep.name}</a>.
        </p>
      </section>
    </>
  );
}
