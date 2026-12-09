import { useState, type ReactNode } from "react";
import { money, pct, type ModelRow, type Scenario } from "@/lib/data";
import { navigate } from "@/lib/router";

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

export function MetBars({ rows }: { rows: ModelRow[] }) {
  const [tip, setTip] = useState<Tip>(null);
  return (
    <div className="bars" onMouseLeave={() => setTip(null)}>
      {rows.map((r) => {
        const rate = pct(r.expected_met, r.scored_runs);
        return (
          <button
            type="button"
            key={r.id}
            className="bar-row"
            onClick={() => navigate(`/model/${encodeURIComponent(r.id)}`)}
            onMouseMove={(e) => {
              const box = (e.currentTarget.parentElement as HTMLElement).getBoundingClientRect();
              setTip({
                x: e.clientX - box.left,
                y: e.clientY - box.top,
                content: (
                  <>
                    <strong>{r.id}</strong>
                    <span>
                      {r.expected_met} of {r.scored_runs} runs met expectation
                    </span>
                    <span>{r.agent_errors ? `${r.agent_errors} provider errors not scored` : "Click for every run"}</span>
                  </>
                ),
              });
            }}
            aria-label={`${r.name}: ${rate}% met expectation. Open runs.`}
          >
            <span className="bar-name">
              {r.name}
              <span className="bar-vendor">{r.vendor}</span>
            </span>
            <span className="bar-track">
              <span className="bar-fill" style={{ width: `${Math.max(rate, 0.6)}%` }} />
            </span>
            <span className="bar-value">{rate}%</span>
          </button>
        );
      })}
      <Tooltip tip={tip} />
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
      <div className="heat" style={{ gridTemplateColumns: `minmax(116px, 168px) repeat(${files.length}, minmax(34px, 1fr))` }}>
        <span />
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
        <span>Runs that met expectation, of {repeats}</span>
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
            aria-label={`${row.name}, ${scenarios[f].title}: ${s.expected_met} of ${s.runs} met`}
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
                      {s.expected_met} of {s.runs} met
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

/** Reliability against cost per run. Log x-axis because prices span two orders of magnitude. */
export function CostScatter({ rows }: { rows: ModelRow[] }) {
  const [active, setActive] = useState<string | null>(null);
  const W = 680;
  const H = 380;
  const pad = { l: 48, r: 24, t: 28, b: 40 };
  const costs = rows.map((r) => Math.max(r.costPerRun, 0.00005));
  const lo = Math.log10(Math.min(...costs) / 1.6);
  const hi = Math.log10(Math.max(...costs) * 1.6);
  const x = (c: number) => pad.l + ((Math.log10(Math.max(c, 0.00005)) - lo) / (hi - lo)) * (W - pad.l - pad.r);
  const y = (rate: number) => pad.t + (1 - rate) * (H - pad.t - pad.b);
  const ticks = [0.0001, 0.001, 0.01].filter((t) => Math.log10(t) >= lo && Math.log10(t) <= hi);
  const hovered = rows.find((r) => r.id === active);

  // Selective direct labels: place greedily from the most reliable down and skip any label that
  // would overlap one already placed or another dot. Unlabeled dots name themselves on hover/focus.
  const labels = new Map<string, { x: number; y: number; anchor: "start" | "middle" | "end" }>();
  const boxes: { x0: number; x1: number; y0: number; y1: number }[] = [];
  for (const r of [...rows].sort((a, b) => b.metRate - a.metRate || a.costPerRun - b.costPerRun)) {
    const cx = x(r.costPerRun);
    const cy = y(r.metRate);
    const width = r.name.length * 6.2;
    const candidates = [
      { anchor: "start" as const, lx: cx + 10, ly: cy + 4, x0: cx + 10 },
      { anchor: "end" as const, lx: cx - 10, ly: cy + 4, x0: cx - 10 - width },
      { anchor: "middle" as const, lx: cx, ly: cy - 12, x0: cx - width / 2 },
      { anchor: "middle" as const, lx: cx, ly: cy + 20, x0: cx - width / 2 },
    ];
    for (const c of candidates) {
      const box = { x0: c.x0, x1: c.x0 + width, y0: c.ly - 11, y1: c.ly + 3 };
      const fits = box.x0 >= pad.l && box.x1 <= W - 4 && box.y0 >= 0;
      const clear = boxes.every((b) => box.x1 < b.x0 || box.x0 > b.x1 || box.y1 < b.y0 || box.y0 > b.y1);
      const dotClear = rows.every((o) => {
        const ox = x(o.costPerRun);
        const oy = y(o.metRate);
        return o.id === r.id || ox < box.x0 - 5 || ox > box.x1 + 5 || oy < box.y0 - 5 || oy > box.y1 + 5;
      });
      if (fits && clear && dotClear) {
        boxes.push(box);
        labels.set(r.id, { x: c.lx, y: c.ly, anchor: c.anchor });
        break;
      }
    }
  }

  return (
    <div className="scatter">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Met expectation against cost per run, by model">
        {[0, 0.25, 0.5, 0.75, 1].map((v) => (
          <g key={v}>
            <line className="grid" x1={pad.l} x2={W - pad.r} y1={y(v)} y2={y(v)} />
            <text className="axis" x={pad.l - 8} y={y(v) + 4} textAnchor="end">
              {v * 100}%
            </text>
          </g>
        ))}
        {ticks.map((t) => (
          <text key={t} className="axis" x={x(t)} y={H - pad.b + 20} textAnchor="middle">
            ${t}
          </text>
        ))}
        <text className="axis" x={W - pad.r} y={H - 6} textAnchor="end">
          cost per run (log scale) →
        </text>
        {rows.map((r) => {
          const cx = x(r.costPerRun);
          const cy = y(r.metRate);
          const label =
            labels.get(r.id) ?? (active === r.id ? { x: cx + 10, y: cy - 12, anchor: "start" as const } : null);
          return (
            <g
              key={r.id}
              className={`dot${active && active !== r.id ? " dim" : ""}`}
              tabIndex={0}
              role="link"
              aria-label={`${r.name}: ${pct(r.expected_met, r.scored_runs)}% met, ${money(r.costPerRun)} per run`}
              onMouseEnter={() => setActive(r.id)}
              onMouseLeave={() => setActive(null)}
              onFocus={() => setActive(r.id)}
              onBlur={() => setActive(null)}
              onClick={() => navigate(`/model/${encodeURIComponent(r.id)}`)}
              onKeyDown={(e) => e.key === "Enter" && navigate(`/model/${encodeURIComponent(r.id)}`)}
            >
              <circle cx={cx} cy={cy} r={14} className="hit" />
              <circle cx={cx} cy={cy} r={5} className="mark" />
              {label && (
                <text className="dot-label" x={label.x} y={label.y} textAnchor={label.anchor}>
                  {r.name}
                </text>
              )}
            </g>
          );
        })}
      </svg>
      <p className="chart-note" aria-live="polite">
        {hovered
          ? `${hovered.id}: ${hovered.expected_met}/${hovered.scored_runs} met, ${money(hovered.costPerRun)} per run`
          : "Hover or focus a model. Cheaper is left, more reliable is up."}
      </p>
    </div>
  );
}
