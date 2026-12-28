import { Marks, MarksKey } from "@/components/Marks";
import type { ModelRow } from "@/lib/home";
import { modelName } from "@/lib/names";

/** Each model with no extra check: right, false "done", and what a right task costs. */
export function ScoreTable({ rows, caption }: { rows: ModelRow[]; caption: string }) {
  return (
    <table className="trust">
      <caption className="sr-only">{caption}</caption>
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
        {rows.map((r) => (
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
  );
}
