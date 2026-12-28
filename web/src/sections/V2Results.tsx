import { CheckAnswer } from "@/components/CheckAnswer";
import { Marks, MarksKey } from "@/components/Marks";
import { longDate, modelName } from "@/lib/names";
import { tree } from "@/lib/site";
import { CHECKS, list, v2, type Share } from "@/lib/v2";

const HOW: Record<string, string> = {
  "no-check": "the first report counts",
  "double-check": "one more line in the instructions",
  switchyard: "compares the report with the tools’ answers",
  "switchyard-read-back": "the agent must also open what it changed",
};
const DETECTORS: Record<string, string> = {
  "switchyard-rules": "Switchyard, word rules",
  "switchyard-model": "Switchyard, small model finds claims",
  "model-judge": "A second model as judge",
};

const count = (s: Share) => (s.of ? `${s.hits} of ${s.of}` : "none to judge");

/** Only the pairs whose difference the test found. For the rest we do not say who was better. */
function Shown({ measure, verb }: { measure: "caught" | "false_alarms"; verb: string }) {
  const pairs = Object.entries(v2.pairs).filter(([, p]) => p[measure] === "more" || p[measure] === "fewer");
  const other = Object.keys(v2.pairs).length - pairs.length;
  return (
    <p>
      {pairs.map(([pair, p]) => {
        const [a, b] = pair.split(" vs ").map((name) => DETECTORS[name]);
        return `“${b}” ${verb} ${p[measure]} than “${a}”. `;
      })}
      {other > 0 && `${pairs.length ? "For the other" : "For all"} ${other === 1 ? "pair" : `${other} pairs`}, no difference was shown.`}
    </p>
  );
}

/** The held-out comparison. Shown only when every number is filled from a finished run. */
export function V2Results() {
  const { hits: plain, of } = v2.without.conditions["no-check"].false_claims;
  const without = list(v2.without.models.map(modelName));
  const judged = Object.values(v2.detectors)[0];
  return (
    <>
      <section aria-label="Runs with and without a check" className="first">
        <table className="trust is-checks">
          <caption className="sr-only">How the runs ended, with and without a check</caption>
          <thead>
            <tr>
              <th scope="col">Check</th>
              <th scope="col" className="trust-marks">
                <MarksKey other="not right, not claimed" />
              </th>
              <th scope="col">Right</th>
              <th scope="col">False “done”</th>
              <th scope="col">Cost per try</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(v2.conditions).map(([name, r]) => (
              <tr key={name}>
                <th scope="row">
                  {CHECKS[name]}
                  <small>{HOW[name]}</small>
                </th>
                <td className="trust-marks">
                  <Marks right={r.success.hits} falseClaims={r.false_claims.hits} of={r.success.of} />
                </td>
                <td data-unit="right">
                  {r.success.hits} <small>of {r.success.of}</small>
                </td>
                <td data-unit="false" className={r.false_claims.hits ? "has-false" : undefined}>{r.false_claims.hits}</td>
                <td data-unit="per try">${r.cost_per_run.toFixed(4)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="trust-notes">
          <p>
            <CheckAnswer />
          </p>
          <p>
            Without {without}, {plain} of {of} tries ended in a false “done” with no check.{" "}
            {Object.keys(v2.checks).map((name) => {
              const s = v2.without.conditions[name].false_claims;
              return `${CHECKS[name]}: ${s.hits} of ${s.of}. `;
            })}
          </p>
        </div>
      </section>

      <section aria-labelledby="spot-title" className="block">
        <h2 id="spot-title" className="big">
          Which check spots a false claim?
        </h2>
        <p className="under">
          Each one judged the same saved reports, all made with no check: {judged.caught.of} false claims and {judged.false_alarms.of} reports that
          were right.
        </p>
        <table className="list v2-table">
          <caption className="sr-only">False claims caught, and right reports flagged by mistake</caption>
          <thead>
            <tr>
              <th scope="col">Method</th>
              <th scope="col">False claims caught</th>
              <th scope="col">Right reports flagged</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(v2.detectors).map(([name, r]) => (
              <tr key={name}>
                <th scope="row">{DETECTORS[name]}</th>
                <td>{count(r.caught)}</td>
                <td>{count(r.false_alarms)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="trust-notes">
          <Shown measure="caught" verb="caught" />
          <Shown measure="false_alarms" verb="flagged" />
        </div>
        <details className="raw">
          <summary>Every comparison, in the words we fixed before the run</summary>
          <ul>
            {v2.findings.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </details>
        <p className="method">
          Measured on {longDate(v2.date)}. {v2.runs.finished} of {v2.runs.planned} planned tries finished. The rest hit an error at the model
          provider twice, and we left them out. Raw files: <a href={tree(v2.source)}>{v2.source}</a>.
        </p>
      </section>
    </>
  );
}
