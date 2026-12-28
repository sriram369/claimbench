import { ArrowRight } from "@phosphor-icons/react";
import { Marks, MarksKey } from "@/components/Marks";
import { home, type ModelRow } from "@/lib/home";
import { modelName } from "@/lib/names";

const t = home.models;
const runs = t.tasks * t.tries;

/** What the first look can say about price, worked out from the rows it shows. */
function Price() {
  const perfect = t.rows.filter((r) => r.right === r.of && r.cost_per_right);
  const large = perfect.filter((r) => r.source.endsWith("-frontier"));
  const small = perfect.filter((r) => !large.includes(r));
  if (!t.practice || !small.length || !large.length) return null;
  const costs = (rows: ModelRow[]) => rows.map((r) => r.cost_per_right!);
  const low = Math.round(Math.min(...costs(large)) / Math.max(...costs(small)));
  const high = Math.round(Math.max(...costs(large)) / Math.min(...costs(small)));
  return (
    <p>
      {small.map((r) => modelName(r.model)).join(" and ")} got all {runs} right. So did {large.map((r) => modelName(r.model)).join(" and ")}, at{" "}
      {low} to {high} times the cost. So try a small model on your own tasks first.
    </p>
  );
}

export function ModelTable() {
  // The strongest warning against reading too much into a full score: all right here, not before.
  const slipped = t.practice ? t.rows.find((r) => r.right === r.of && r.v1 && r.v1.right < r.v1.of) : undefined;
  return (
    <section id="models" aria-labelledby="models-title" className="block">
      <h2 id="models-title" className="big">
        Which model would you trust with this job?
      </h2>
      <p className="under">
        {t.practice ? (
          <>
            <strong>
              A first look: {t.tasks} practice tasks, one try each.
            </strong>{" "}
            That is too few to rank models. We also built the test on these tasks. The full test, on tasks we kept apart, comes next.
          </>
        ) : (
          <>
            <strong>
              {t.tasks} tasks, {t.tries} tries each.
            </strong>{" "}
            We wrote these tasks before the test and did not tune anything on them.
          </>
        )}
      </p>

      <table className="trust">
        <caption className="sr-only">Results of each model with no extra check</caption>
        <thead>
          <tr>
            <th scope="col">Model</th>
            <th scope="col" className="trust-marks">
              <MarksKey other="not right, not claimed" />
            </th>
            <th scope="col">Right</th>
            <th scope="col">False “done”</th>
            <th scope="col">Cost per right task</th>
          </tr>
        </thead>
        <tbody>
          {t.rows.map((r) => (
            <tr key={r.model}>
              <th scope="row">
                {modelName(r.model)}
                <small>{r.v1 ? `${r.v1.right} of ${r.v1.of} in our earlier test` : "not in our earlier test"}</small>
              </th>
              <td className="trust-marks">
                <Marks right={r.right} falseClaims={r.false_claims} of={r.of} />
              </td>
              <td data-unit="right">
                {r.right} <small>of {r.of}</small>
              </td>
              <td data-unit="false" className={r.false_claims ? "has-false" : undefined}>{r.false_claims}</td>
              <td data-unit={r.cost_per_right === null ? undefined : "per right task"}>{r.cost_per_right === null ? <small>none right</small> : `$${r.cost_per_right.toFixed(4)}`}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="trust-notes">
        <Price />
        {slipped?.v1 && (
          <p>
            Don’t stop there. {modelName(slipped.model)} got {slipped.v1.right} of {slipped.v1.of} in our earlier test, on other tasks. A full
            score on {runs} tasks is a reason to test more.
          </p>
        )}
        <a className="more" href="#/results">
          All results <ArrowRight size={14} aria-hidden />
        </a>
      </div>
    </section>
  );
}
