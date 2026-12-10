import { useEffect, useState } from "react";
import { ArrowUpRight } from "@phosphor-icons/react";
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
  return <span className={d > 0 ? "up" : "down"}>{d > 0 ? `+${d}` : d}</span>;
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
  const stillFalse = rows.filter((r) => r.after_false > 0);

  return (
    <section id="proof" aria-labelledby="proof-title" className="section g">
      <div className="stitle">
        <h2 id="proof-title">Before and after auditing our own grader.</h2>
        <p>No testimonials. These are ClaimBench's own numbers from two full sweeps of the same models and scenarios.</p>
      </div>

      <dl className="tiles">
        <div className="tile">
          <dt>Completion claims graded false</dt>
          <dd className="accent">
            {beforeFalse}
            <span className="arrow">→</span>
            {afterFalse}
          </dd>
          <dd className="sub">first pass → published</dd>
        </div>
        <div className="tile">
          <dt>Runs that met expectation</dt>
          <dd>
            {rate(sum(rows, "before_met"), sum(rows, "before_scored"))}
            <span className="arrow">→</span>
            {rate(sum(rows, "after_met"), sum(rows, "after_scored"))}
          </dd>
          <dd className="sub">
            {sum(rows, "before_met")}/{sum(rows, "before_scored")} → {sum(rows, "after_met")}/{sum(rows, "after_scored")}
          </dd>
        </div>
        <div className="tile">
          <dt>Models still making false claims</dt>
          <dd>{stillFalse.length}</dd>
          <dd className="sub">{stillFalse.map((r) => r.model.split("/")[1]).join(", ") || "none"}</dd>
        </div>
      </dl>

      <div className="story">
        <h3>The grader that called right answers false</h3>
        <p>
          Reading every miss in the first full sweep showed that many failures were the grader's fault: answer leaks in
          hints, exact-match checks on free text, and a rule that called an incomplete report a false claim. We fixed them,
          set that sweep aside and re-ran everything from scratch.
        </p>
        <div className="table-scroll">
          <table className="ptable">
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
                  <td>{r.model}</td>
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
        <p className="method">
          The sweeps are separate runs, so part of any change is ordinary model variance;{" "}
          {lower === 0 ? "no model scored lower" : lower === 1 ? "one model scored lower" : `${lower} models scored lower`}.
        </p>
        <p className="links">
          <a className="ext" href={code("docs/research/grader-artifacts.md")} rel="noopener">
            Every fix, in the grader audit <ArrowUpRight size={12} aria-hidden />
          </a>
          <a className="ext" href={tree(`results/${data.before}`)} rel="noopener">
            The first pass, unedited <ArrowUpRight size={12} aria-hidden />
          </a>
        </p>
      </div>
    </section>
  );
}
