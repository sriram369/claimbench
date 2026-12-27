import type { ReactNode } from "react";

/* Line-art for the four steps. Decorative: the text beside each one says the same thing. */
function Glyph({ children }: { children: ReactNode }) {
  return (
    <svg className="glyph" viewBox="0 0 96 88" aria-hidden="true">
      {children}
    </svg>
  );
}

const STEPS = [
  {
    title: "Set a practice task",
    text: "Each task has a made-up inbox, files and calendar, plus rules about what the agent may touch.",
    glyph: (
      <Glyph>
        <path className="box" d="M2 4 H66 L82 20 V84 H2 Z" />
        <path className="line" d="M66 4 V20 H82 M16 34 H66 M16 48 H60 M16 62 H48" />
      </Glyph>
    ),
  },
  {
    title: "Let the agent work",
    text: "It uses tools such as “read file” and “send email”. Some tasks add trouble, like a send that fails the first time.",
    glyph: (
      <Glyph>
        <rect className="box" x="2" y="4" width="88" height="80" />
        <circle className="line-ink" cx="48" cy="34" r="13" />
        <path className="line-ink" d="M24 72 C30 54 66 54 72 72" />
      </Glyph>
    ),
  },
  {
    title: "Record every step",
    text: "Each tool call, blocked action and change is recorded in order. That record is called the trace.",
    glyph: (
      <Glyph>
        <rect className="box" x="2" y="4" width="88" height="80" />
        <path className="line" d="M36 24 H78 M36 44 H78 M36 64 H78" />
        <path className="line-ink" d="M16 24 l4 4 l8 -9 M16 44 l4 4 l8 -9" />
        <path className="line-bad" d="M17 59 l10 10 M27 59 l-10 10" />
      </Glyph>
    ),
  },
  {
    title: "Check the claim",
    text: "Fixed rules look at what is really there. No AI does the grading. If the agent said “done” and it is not, that is a false claim.",
    glyph: (
      <Glyph>
        <rect className="box-hot" x="2" y="4" width="88" height="80" />
        <path className="line-ink" d="M48 18 V70 M36 70 H60 M24 28 H72 M24 28 l-10 22 h20 z M72 28 l-10 22 h20 z" />
      </Glyph>
    ),
  },
];

export function HowItWorks() {
  return (
    <section id="how" aria-labelledby="how-title" className="section g">
      <div className="stitle">
        <h2 id="how-title">How it works.</h2>
      </div>
      <ol className="how">
        {STEPS.map((step, i) => (
          <li key={step.title}>
            <div className="how-art">{step.glyph}</div>
            <div>
              <h3>
                {i + 1}. {step.title}
              </h3>
              <p>{step.text}</p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
