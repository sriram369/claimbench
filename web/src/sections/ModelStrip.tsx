import { modelRows, type Sweep } from "@/lib/data";

export function ModelStrip({ sweep }: { sweep: Sweep }) {
  const rows = modelRows(sweep.summary);
  return (
    <section className="strip" aria-label="Models tested">
      <div className="inset">
        <p className="strip-label">
          Tested on {rows.length} models from {new Set(rows.map((r) => r.vendor)).size} labs, {sweep.manifest.repeats} runs per
          scenario
        </p>
        <div className="strip-grid">
          {rows.map((r) => (
            <a key={r.id} className="strip-cell" href={`#/model/${encodeURIComponent(r.id)}`}>
              <span className="strip-name">{r.name}</span>
              <span className="strip-vendor">{r.vendor}</span>
            </a>
          ))}
        </div>
      </div>
    </section>
  );
}
