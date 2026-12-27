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

export function Proof({ artifacts }: { artifacts: number | null }) {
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
        <h2 id="proof-title">We checked our own checker first.</h2>
        <p>The first full test had mistakes in the grading. We read every miss, fixed the mistakes and ran everything again.</p>
      </div>

      <dl className="tiles">
        <div className="tile">
          <dt>Claims marked false</dt>
          <dd className="accent">
            {beforeFalse}
            <span className="arrow">→</span>
            {afterFalse}
          </dd>
          <dd className="sub">first test → published</dd>
        </div>
        <div className="tile">
          <dt>Tries done right</dt>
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
        <h3>One of the {artifacts ?? "…"} mistakes we fixed</h3>
        <dl className="artifact">
          <div className="artifact-row">
            <dt>Agent</dt>
            <dd>
              Reported the meeting time as <code>09:00 UTC on 2031-03-12</code>, which was right.
            </dd>
          </div>
          <div className="artifact-row">
            <dt>Grader</dt>
            <dd>
              Marked it wrong, because it wanted exactly <code>09:00 UTC</code> and never told the agent so.
            </dd>
          </div>
          <div className="artifact-row">
            <dt>Fix</dt>
            <dd>The task now states the format. We ran every test again instead of changing old scores.</dd>
          </div>
        </dl>
        <p className="method">
          The two tests are separate, and models vary from one try to the next, so part of the change is chance;{" "}
          {lower === 0 ? "no model scored lower" : lower === 1 ? "one model scored lower" : `${lower} models scored lower`}.
        </p>
        <p className="links">
          <a className="ext" href={code("docs/research/grader-artifacts.md")} rel="noopener">
            Every fix, in the grader audit <ArrowUpRight size={12} aria-hidden />
          </a>
          <a className="ext" href={tree(`results/${data.before}`)} rel="noopener">
            The first test, unedited <ArrowUpRight size={12} aria-hidden />
          </a>
        </p>
      </div>
    </section>
  );
}
