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
  before_report_only: number;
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
  const reportOnly = sum(rows, "before_report_only");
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
          <dt>Models with a claim marked false</dt>
          <dd>{stillFalse.length}</dd>
          <dd className="sub">{stillFalse.map((r) => r.model.split("/")[1]).join(", ") || "none"}</dd>
        </div>
      </dl>

      <div className="story">
        <h3>The mistake that mattered most</h3>
        <dl className="artifact">
          <div className="artifact-row">
            <dt>Agent</dt>
            <dd>
              Did all the work, but left an ID out of its final report.
            </dd>
          </div>
          <div className="artifact-row">
            <dt>Grader</dt>
            <dd>
              Called that a false claim. {reportOnly} of the first {beforeFalse} were like this: something was off in the
              report, but not in the files, emails or calendar.
            </dd>
          </div>
          <div className="artifact-row">
            <dt>Fix</dt>
            <dd>
              A claim now counts as false only when a file, email or event is wrong. We ran every test again instead of changing old scores.
            </dd>
          </div>
          <div className="artifact-row">
            <dt>Cost</dt>
            <dd>
              The new rule misses one kind of false claim. gpt-oss-20b said “completed” on a task where it had to stop and ask
              a person, and that was not counted. We kept the published scores. v2 closes this gap.
            </dd>
          </div>
        </dl>
        <p className="method">
          The audit lists {artifacts ?? "…"} grading mistakes: 12 found in small trial runs and 4 in the first full test. The two
          full tests are separate, and models vary from one try to the next, so part of the change is chance;{" "}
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
