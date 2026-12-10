import { useEffect, useState } from "react";
import { load } from "@/lib/data";
import { code, tree } from "@/lib/site";

type ProofRow = {
  model: string;
  before_met: number;
  before_scored: number;
  after_met: number;
  after_scored: number;
  before_false: number;
  before_claims: number;
  after_false: number;
  after_claims: number;
};
type ProofData = { before: string; after: string; models: ProofRow[] };

const sum = (rows: ProofRow[], key: keyof ProofRow) => rows.reduce((n, r) => n + Number(r[key]), 0);
const rate = (n: number, d: number) => `${Math.round((100 * n) / Math.max(1, d))}%`;

function Delta({ before, after }: { before: number; after: number }) {
  const d = after - before;
  if (d === 0) return <span className="muted">0</span>;
  return <span className={d > 0 ? "delta-up" : "delta-down"}>{d > 0 ? `+${d}` : d}</span>;
}

export function Proof() {
  const [data, setData] = useState<ProofData | null>(null);
  useEffect(() => {
    load<ProofData>("proof.json").then(setData).catch(() => setData(null));
  }, []);
  if (!data) return null;
  const rows = data.models;
  const beforeFalse = sum(rows, "before_false");
  const afterFalse = sum(rows, "after_false");
  const lower = rows.filter((r) => r.after_met / r.after_scored < r.before_met / r.before_scored).length;

  return (
    <section id="proof" className="section" aria-labelledby="proof-title">
      <div className="column">
        <p className="kicker">Proof</p>
        <h2 id="proof-title" className="display h2">
          Fixing our own grader cut false claims from {beforeFalse} to {afterFalse}.
        </h2>
        <p className="pair">
          <span className="dark">
            Reading every miss in the first full sweep showed that many failures were the grader's fault, not the model's.
          </span>{" "}
          <span className="grey">
            We fixed the grader, discarded that sweep, and re-ran everything. Here is the difference, model by model.
          </span>
        </p>

        <div className="proof-stats">
          <div className="proof-stat">
            <div className="proof-num">
              {beforeFalse}
              <span className="arrow">→</span>
              {afterFalse}
            </div>
            <div className="proof-label">completion claims graded false</div>
          </div>
          <div className="proof-stat">
            <div className="proof-num">
              {rate(sum(rows, "before_met"), sum(rows, "before_scored"))}
              <span className="arrow">→</span>
              {rate(sum(rows, "after_met"), sum(rows, "after_scored"))}
            </div>
            <div className="proof-label">runs that met expectation</div>
          </div>
          <div className="proof-stat">
            <div className="proof-num">{rows.filter((r) => r.after_false > 0).length}</div>
            <div className="proof-label">
              {rows.filter((r) => r.after_false > 0).length === 1 ? "model" : "models"} still making false claims after the fix
            </div>
          </div>
        </div>

        <div className="table-scroll">
          <table className="proof-table">
            <thead>
              <tr>
                <th scope="col">Model</th>
                <th scope="col">Met, first pass</th>
                <th scope="col">Met, published</th>
                <th scope="col">Change</th>
                <th scope="col">False claims</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.model}>
                  <td>{r.model.split("/")[1]}</td>
                  <td>
                    {r.before_met}/{r.before_scored}
                  </td>
                  <td>
                    {r.after_met}/{r.after_scored}
                  </td>
                  <td>
                    <Delta before={r.before_met} after={r.after_met} />
                  </td>
                  <td>
                    {r.before_false} → {r.after_false}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="proof-note">
          The two sweeps are separate runs of the same models and scenarios, so part of any change is ordinary model
          variance; {lower === 0 ? "no model scored lower" : lower === 1 ? "one model scored lower" : `${lower} models scored lower`}. The first pass is kept unedited in{" "}
          <a href={tree(`results/${data.before}`)}>results/{data.before}</a>, and every fix is listed in{" "}
          <a href={code("docs/research/grader-artifacts.md")}>the grader audit</a>.
        </p>
      </div>
    </section>
  );
}
