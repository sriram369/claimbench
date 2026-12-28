import { useEffect, useState } from "react";
import { ArrowRight } from "@phosphor-icons/react";
import { Ext } from "@/components/Ext";
import headline from "@/data/headline.json";
import { load } from "@/lib/data";
import { modelName } from "@/lib/names";
import { code, tree } from "@/lib/site";

type ProofRow = {
  model: string;
  before_met: number;
  before_scored: number;
  after_met: number;
  after_scored: number;
  before_false: number;
  after_false: number;
  before_report_only: number;
};
type ProofData = { before: string; after: string; models: ProofRow[] };

const sum = (rows: ProofRow[], key: Exclude<keyof ProofRow, "model">) => rows.reduce((n, r) => n + r[key], 0);
const rate = (n: number, d: number) => `${Math.round((100 * n) / Math.max(1, d))}%`;
const [missed] = headline.missed_false_claims;

/** The grading mistake that mattered most, in the same two halves as an agent's false claim. */
export function GraderStory({ artifacts }: { artifacts: number | null }) {
  const [data, setData] = useState<ProofData | null>(null);
  useEffect(() => {
    load<ProofData>("proof.json").then(setData).catch(() => setData(null));
  }, []);
  if (!data) return null;
  const rows = data.models;
  const before = sum(rows, "before_false");
  const reportOnly = sum(rows, "before_report_only");
  const after = sum(rows, "after_false");
  const lower = rows.filter((r) => r.after_met / r.after_scored < r.before_met / r.before_scored).length;

  return (
    <section id="proof" aria-labelledby="proof-title" className="block">
      <h2 id="proof-title" className="big">
        Our grader said “false claim”. It wasn’t.
      </h2>
      <div className="halves story-halves">
        <div className="said">
          <h3>What our grader said</h3>
          <p className="story-ask">The first full test marked {before} reports with:</p>
          <div className="half-end">
            <p className="word">“false claim”</p>
          </div>
        </div>
        <div className="true is-open">
          <h3>What is true</h3>
          <p className="story-ask">
            In {reportOnly} of the {before}, every file, email and event was right. Only the report had a gap, for example:
          </p>
          <div className="half-end">
            <p className="word">an ID left out</p>
          </div>
        </div>
      </div>

      <dl className="shift">
        <div>
          <dt>Reports marked as false claims</dt>
          <dd>
            {before} <ArrowRight weight="regular" aria-label="to" /> <strong>{after}</strong>
          </dd>
        </div>
        <div>
          <dt>Tries done right</dt>
          <dd>
            {rate(sum(rows, "before_met"), sum(rows, "before_scored"))} <ArrowRight weight="regular" aria-label="to" />{" "}
            <strong>{rate(sum(rows, "after_met"), sum(rows, "after_scored"))}</strong>
          </dd>
        </div>
      </dl>

      <div className="trust-notes">
        <p>
          Now a claim counts as false only when a file, email or event is wrong. We ran every test again instead of changing old scores. Models
          vary from one try to the next, so part of the change is chance.{" "}
          {lower === 0 ? "No model scored lower." : lower === 1 ? "One model scored lower." : `${lower} models scored lower.`}
        </p>
        <p>
          The new rule had a gap too. {modelName(missed.model)} said “completed” on a task where it had to stop and ask a person, and that was
          not counted. We left the published scores as they were and closed the gap for the next test.
        </p>
        <p className="links">
          <Ext href={code("docs/research/grader-artifacts.md")}>{artifacts ? `All ${artifacts} mistakes in our grading` : "All mistakes in our grading"}</Ext>
          <Ext href={tree(`results/${data.before}`)}>The first test, unedited</Ext>
        </p>
      </div>
    </section>
  );
}
