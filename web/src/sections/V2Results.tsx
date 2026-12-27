import { tree } from "@/lib/site";
import { v2, type Share } from "@/lib/v2";

const CONDITIONS: Record<string, string> = {
  "no-check": "No check",
  "double-check": "Told to double-check",
  switchyard: "Switchyard",
  "switchyard-read-back": "Switchyard, must look at its work",
};
const DETECTORS: Record<string, string> = {
  "switchyard-rules": "Switchyard, word rules",
  "switchyard-model": "Switchyard, small model finds claims",
  "model-judge": "A second model as judge",
};

const count = (s: Share) => (s.of ? `${s.hits} of ${s.of}` : "none to judge");

function Table({ caption, head, rows }: { caption: string; head: string[]; rows: string[][] }) {
  return (
    <div className="table-scroll v2-table">
      <table className="results-table">
        <caption>{caption}</caption>
        <thead>
          <tr>
            {head.map((h, i) => (
              <th key={h} scope="col" className={i ? "num" : undefined}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(([name, ...cells]) => (
            <tr key={name}>
              <th scope="row">{name}</th>
              {cells.map((cell, i) => (
                <td key={head[i + 1]} className="num">
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** The marked places for v2. Shows nothing until every one is filled from a held-out run. */
export function V2Results() {
  if (!v2.published) return null;
  return (
    <div className="v2-results">
      <h3>What v2 found</h3>
      <Table
        caption="Does a check help? Runs with and without one"
        head={["Condition", "Ended in a false claim", "Right in full"]}
        rows={Object.entries(v2.conditions).map(([k, r]) => [CONDITIONS[k], count(r.false_claims), count(r.success)])}
      />
      <Table
        caption="Which method spots a false claim? All judged the same saved runs"
        head={["Method", "False claims caught", "Right reports flagged"]}
        rows={Object.entries(v2.detectors).map(([k, r]) => [DETECTORS[k], count(r.caught), count(r.false_alarms)])}
      />
      <ul>
        {v2.findings.map((line) => (
          <li key={line}>{line}</li>
        ))}
      </ul>
      <p className="method">
        {v2.runs.finished} of {v2.runs.planned} planned runs finished. With 24 tasks, only large differences can show. Raw
        files: <a href={tree(v2.source)}>{v2.source}</a>.
      </p>
    </div>
  );
}
