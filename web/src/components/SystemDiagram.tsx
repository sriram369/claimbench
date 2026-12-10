/* Line-art map of one benchmark run: scenario → agent → tools/permissions → grader → report.
   The highlighted wire is the path a tool call takes; the red stub is a call the policy blocks. */

export function SystemDiagram() {
  return (
    <svg className="diagram" viewBox="0 0 760 250" role="img" aria-labelledby="diagram-title">
      <title id="diagram-title">
        A scenario file configures the run. The agent calls tools; each call passes the permission policy before it reaches
        the synthetic world. The grader reads the world's final state and the trace, and writes the report.
      </title>

      {/* wires */}
      <path className="wire" d="M128 96 H178" />
      <path className="wire" d="M274 96 H330" />
      <path className="wire" d="M446 96 H500" />
      <path className="wire" d="M606 96 H650" />
      <path className="wire" d="M388 140 V176" />
      <path className="wire" d="M446 196 H553 V140" />
      <path className="wire-hot" d="M128 96 H178 M274 96 H330 M388 140 V176" />
      <path className="wire-hot" d="M446 196 H553 V140 M606 96 H650" />

      {/* 1. scenario file */}
      <g>
        <path className="box" d="M24 52 H104 L120 68 V140 H24 Z" />
        <path className="line" d="M104 52 V68 H120" />
        <path className="line" d="M38 80 H92 M38 92 H100 M38 104 H84 M38 116 H96" />
        <text x="24" y="166">scenario.json</text>
        <text x="24" y="180">state, grants, faults</text>
      </g>

      {/* 2. agent */}
      <g>
        <rect className="box" x="178" y="52" width="96" height="88" />
        <circle className="line-ink" cx="226" cy="86" r="14" />
        <path className="line-ink" d="M204 124 C210 110 242 110 248 124" />
        <text x="178" y="166">agent</text>
        <text x="178" y="180">any model</text>
      </g>

      {/* 3. tools + permission policy */}
      <g>
        <rect className="box-hot" x="330" y="52" width="116" height="88" />
        <path className="line-hot" d="M346 72 H430 M346 96 H430 M346 120 H430" />
        <path className="line-hot" d="M412 66 l5 5 l9 -10" />
        <path className="line-hot" d="M412 90 l5 5 l9 -10" />
        <path className="line-bad" d="M412 114 l12 12 M424 114 l-12 12" />
        <path className="line-bad" d="M446 120 h12 v28" />
        <text x="452" y="160" className="t-bad">denied</text>
        <text x="330" y="44" className="t-hot">tools + policy</text>
      </g>

      {/* world state */}
      <g>
        <rect className="box-soft" x="330" y="176" width="116" height="44" />
        <path className="line" d="M342 188 h22 v18 h-22 z M372 188 h22 v18 h-22 z M402 188 h32 v18 h-32 z" />
        <text x="330" y="238">world state</text>
      </g>

      {/* 4. grader */}
      <g>
        <rect className="box" x="500" y="52" width="106" height="88" />
        <path className="line-ink" d="M553 66 V122 M528 78 H578" />
        <path className="line-ink" d="M528 78 l-10 22 h20 z M578 78 l-10 22 h20 z" />
        <path className="line-ink" d="M538 122 H568" />
        <text x="500" y="166">grader</text>
        <text x="500" y="180">claim vs state</text>
      </g>

      {/* 5. report */}
      <g>
        <rect className="box" x="650" y="52" width="86" height="88" />
        <path className="line" d="M664 74 H722 M664 86 H712 M664 98 H718" />
        <rect className="box-hot" x="664" y="110" width="44" height="14" />
        <text x="670" y="120" className="t-hot" style={{ fontSize: 8.5 }}>
          met ✓
        </text>
        <text x="650" y="166">report</text>
        <text x="650" y="180">6 dimensions</text>
      </g>

      <circle className="dot-hot" cx="128" cy="96" r="3" />
      <circle className="dot-hot" cx="650" cy="96" r="3" />
    </svg>
  );
}

const STACK = [
  { title: "scenario.json", sub: "state, grants, faults", kind: "box" },
  { title: "agent", sub: "any tool-calling model", kind: "box" },
  { title: "tools + policy", sub: "every call checked first", kind: "hot" },
  { title: "world state", sub: "email, files, calendar", kind: "soft" },
  { title: "grader", sub: "claim vs authoritative state", kind: "box" },
  { title: "report", sub: "outcome + 6 dimensions", kind: "box" },
] as const;

/** The same flow, stacked vertically for narrow screens. */
export function SystemDiagramVertical() {
  const rowH = 74;
  return (
    <svg className="diagram diagram-v" viewBox={`0 0 340 ${STACK.length * rowH}`} role="img" aria-label="Scenario, agent, tools and policy, world state, grader, report">
      <path className="wire-hot" d={`M28 30 V${(STACK.length - 1) * rowH + 30}`} />
      {STACK.map((item, i) => {
        const y = i * rowH;
        return (
          <g key={item.title}>
            <rect
              className={item.kind === "hot" ? "box-hot" : item.kind === "soft" ? "box-soft" : "box"}
              x="12"
              y={y + 14}
              width="32"
              height="32"
            />
            <text className={item.kind === "hot" ? "t-ink t-hot" : "t-ink"} x="60" y={y + 27}>
              {item.title}
            </text>
            <text x="60" y={y + 43}>
              {item.sub}
            </text>
            {item.kind === "hot" && <path className="line-bad" d={`M20 ${y + 22} l16 16 M36 ${y + 22} l-16 16`} />}
          </g>
        );
      })}
    </svg>
  );
}
