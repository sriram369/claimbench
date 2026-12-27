import { useState, type CSSProperties, type ReactNode } from "react";
import type { ModelRow, Scenario } from "@/lib/data";

/* Charts follow the dataviz method: one hue per job, thin marks with rounded data ends, recessive
   axes, direct labels, a hover layer on every mark, and a table view next to each chart. */

type Tip = { x: number; y: number; content: ReactNode } | null;

function Tooltip({ tip }: { tip: Tip }) {
  if (!tip) return null;
  return (
    <div className="chart-tip" style={{ left: tip.x, top: tip.y }} role="status">
      {tip.content}
    </div>
  );
}

export function Heatmap({
  rows,
  scenarios,
  repeats,
}: {
  rows: ModelRow[];
  scenarios: Record<string, Scenario>;
  repeats: number;
}) {
  const [tip, setTip] = useState<Tip>(null);
  const files = Object.keys(scenarios);
  return (
    <div className="heat-wrap" onMouseLeave={() => setTip(null)}>
      <div className="heat" style={{ "--cols": files.length } as CSSProperties}>
        <span className="heat-corner" />
        {files.map((f) => (
          <a key={f} className="heat-col" href={`#/scenario/${encodeURIComponent(f)}`} title={scenarios[f].title}>
            {f.slice(0, 2)}
          </a>
        ))}
        {rows.map((r) => (
          <HeatRow key={r.id} row={r} files={files} scenarios={scenarios} repeats={repeats} setTip={setTip} />
        ))}
      </div>
      <Tooltip tip={tip} />
      <div className="heat-legend" aria-hidden="true">
        <span>Tries done right, of {repeats}</span>
        {[0, 1, 2, 3].map((n) => (
          <span key={n} className="heat-key">
            <i className={`lvl-${n}`} />
            {n}
          </span>
        ))}
      </div>
    </div>
  );
}

function HeatRow({
  row,
  files,
  scenarios,
  repeats,
  setTip,
}: {
  row: ModelRow;
  files: string[];
  scenarios: Record<string, Scenario>;
  repeats: number;
  setTip: (tip: Tip) => void;
}) {
  return (
    <>
      <span className="heat-row" title={row.id}>
        {row.name}
      </span>
      {files.map((f) => {
        const s = row.scenarios[f];
        if (!s || !s.runs) {
          return (
            <span key={f} className="heat-cell lvl-x" aria-label="no scored runs">
              -
            </span>
          );
        }
        const level = Math.round((repeats * s.expected_met) / s.runs);
        return (
          <a
            key={f}
            className={`heat-cell lvl-${level}`}
            href={`#/scenario/${encodeURIComponent(f)}?model=${encodeURIComponent(row.id)}`}
            aria-label={`${row.name}, ${scenarios[f].title}: ${s.expected_met} of ${s.runs} done right`}
            onMouseMove={(e) => {
              const box = (e.currentTarget.closest(".heat-wrap") as HTMLElement).getBoundingClientRect();
              const outcomes = Object.entries(s.outcomes)
                .map(([k, v]) => `${v}× ${k.replace(/_/g, " ")}`)
                .join(", ");
              setTip({
                x: e.clientX - box.left,
                y: e.clientY - box.top,
                content: (
                  <>
                    <strong>
                      {row.name} · {f.slice(0, 2)} {scenarios[f].title}
                    </strong>
                    <span>
                      {s.expected_met} of {s.runs} done right
                    </span>
                    <span>{outcomes}</span>
                  </>
                ),
              });
            }}
          >
            {s.expected_met}
          </a>
        );
      })}
    </>
  );
}
