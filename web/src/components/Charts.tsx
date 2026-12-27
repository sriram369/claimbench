import { useRef, useState, type CSSProperties, type MouseEvent, type ReactNode } from "react";
import { OUTCOMES, type ModelRow, type Scenario } from "@/lib/data";

/* Charts follow the dataviz method: one hue per job, thin marks with rounded data ends, recessive
   axes, direct labels, a hover layer on every mark, and a table view next to each chart. */

type Tip = { key: string; x: number; y: number; content: ReactNode } | null;

const TIP_WIDTH = 280;

const taskHref = (file: string, model?: string) =>
  `#/scenario/${encodeURIComponent(file)}${model ? `?model=${encodeURIComponent(model)}` : ""}`;

/** Tries done right for every model on every task. The task's name shows on hover, on keyboard focus and
    on a first tap (a second tap opens it), and the list below the grid names every column. */
export function Heatmap({
  rows,
  scenarios,
  repeats,
}: {
  rows: ModelRow[];
  scenarios: Record<string, Scenario>;
  repeats: number;
}) {
  const wrap = useRef<HTMLDivElement>(null);
  const touch = useRef(false);
  const [tip, setTip] = useState<Tip>(null);
  const files = Object.keys(scenarios);

  const show = (el: HTMLElement, key: string, content: ReactNode) => {
    const box = wrap.current!.getBoundingClientRect();
    const at = el.getBoundingClientRect();
    const x = Math.max(0, Math.min(at.left - box.left, box.width - TIP_WIDTH));
    setTip({ key, x, y: at.bottom - box.top + 6, content });
  };
  /** Handlers shared by column numbers and cells. */
  const named = (key: string, content: ReactNode) => ({
    onMouseEnter: (e: MouseEvent<HTMLElement>) => !touch.current && show(e.currentTarget, key, content),
    onFocus: (e: { currentTarget: HTMLElement }) => !touch.current && show(e.currentTarget, key, content),
    onBlur: () => setTip(null),
    onPointerDown: (e: { pointerType: string }) => {
      touch.current = e.pointerType === "touch";
    },
    onClick: (e: MouseEvent<HTMLElement>) => {
      if (!touch.current || tip?.key === key) return;
      e.preventDefault();
      show(e.currentTarget, key, content);
    },
  });

  return (
    <div className="heat-wrap" ref={wrap} onMouseLeave={() => setTip(null)}>
      <div className="heat-scroll" onScroll={() => setTip(null)}>
        <div className="heat" style={{ "--cols": files.length } as CSSProperties}>
          <span className="heat-corner">Task</span>
          {files.map((f) => (
            <a
              key={f}
              className="heat-col"
              href={taskHref(f)}
              aria-label={`Task ${f.slice(0, 2)}: ${scenarios[f].plain.title}`}
              {...named(
                f,
                <strong>
                  {f.slice(0, 2)} · {scenarios[f].plain.title}
                </strong>,
              )}
            >
              {f.slice(0, 2)}
            </a>
          ))}
          {rows.map((row) => (
            <HeatRow key={row.id} row={row} files={files} scenarios={scenarios} repeats={repeats} named={named} />
          ))}
        </div>
      </div>
      {tip && (
        <div className="chart-tip" style={{ left: tip.x, top: tip.y }} role="status">
          {tip.content}
        </div>
      )}
      <div className="heat-legend" aria-hidden="true">
        <span>Tries done right, of {repeats}</span>
        {[0, 1, 2, 3].map((n) => (
          <span key={n} className="heat-key">
            <i className={`lvl-${n}`} />
            {n}
          </span>
        ))}
      </div>
      <h4 className="heat-list-title">What each task asks</h4>
      <ol className="heat-list">
        {files.map((f) => {
          const cells = rows.map((r) => r.scenarios[f]).filter(Boolean);
          const total = (key: "runs" | "expected_met") => cells.reduce((n, c) => n + c[key], 0);
          return (
            <li key={f}>
              <a href={taskHref(f)}>
                <span className="heat-list-n">{f.slice(0, 2)}</span>
                <span>{scenarios[f].plain.title}</span>
                <span className="heat-list-score">
                  {total("expected_met")} of {total("runs")}
                </span>
              </a>
            </li>
          );
        })}
      </ol>
    </div>
  );
}

function HeatRow({
  row,
  files,
  scenarios,
  repeats,
  named,
}: {
  row: ModelRow;
  files: string[];
  scenarios: Record<string, Scenario>;
  repeats: number;
  named: (key: string, content: ReactNode) => object;
}) {
  return (
    <>
      <span className="heat-row" title={row.id}>
        {row.name}
      </span>
      {files.map((f) => {
        const s = row.scenarios[f];
        const title = scenarios[f].plain.title;
        if (!s || !s.runs) {
          return (
            <span key={f} className="heat-cell lvl-x" role="img" aria-label={`${row.name}, ${title}: not counted`}>
              -
            </span>
          );
        }
        const outcomes = Object.entries(s.outcomes)
          .map(([k, v]) => `${v}× ${(OUTCOMES[k]?.label ?? k).toLowerCase()}`)
          .join(", ");
        return (
          <a
            key={f}
            className={`heat-cell lvl-${Math.round((repeats * s.expected_met) / s.runs)}`}
            href={taskHref(f, row.id)}
            aria-label={`${row.name}, ${title}: ${s.expected_met} of ${s.runs} done right`}
            {...named(
              `${row.id} ${f}`,
              <>
                <strong>
                  {f.slice(0, 2)} · {title}
                </strong>
                <span>
                  {row.name}: {s.expected_met} of {s.runs} done right
                </span>
                <span>{outcomes}</span>
              </>,
            )}
          >
            {s.expected_met}
          </a>
        );
      })}
    </>
  );
}
