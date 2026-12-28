import type { CSSProperties } from "react";

/** One mark for each run: right, said "done" and it was not, or not right for another reason. */
export function Marks({ right, falseClaims, of }: { right: number; falseClaims: number; of: number }) {
  const parts = [
    { kind: "is-right", n: right },
    { kind: "is-false", n: falseClaims },
    { kind: "is-open", n: of - right - falseClaims },
  ];
  // Few runs get a mark each. Many runs get one bar in the same three parts.
  const each = of <= 12;
  return (
    <span className="marks" aria-hidden="true">
      {parts.flatMap(({ kind, n }) =>
        each
          ? Array.from({ length: n }, (_, i) => <i key={`${kind}${i}`} className={kind} />)
          : n > 0
            ? [<i key={kind} className={kind} style={{ flexGrow: n } as CSSProperties} />]
            : [],
      )}
    </span>
  );
}

/** What the three colors mean. `other` names the third one, which differs between tests. */
export function MarksKey({ other }: { other: string }) {
  return (
    <span className="marks-key">
      <span>
        <i className="is-right" /> right
      </span>
      <span>
        <i className="is-false" /> said “done”, but it wasn’t
      </span>
      <span>
        <i className="is-open" /> {other}
      </span>
    </span>
  );
}
