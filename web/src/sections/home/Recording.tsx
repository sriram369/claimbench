import { useEffect, useState } from "react";
import { ArrowClockwise, ArrowRight, Pause, Play } from "@phosphor-icons/react";
import headline from "@/data/headline.json";
import { longDate, modelName } from "@/lib/names";
import { toolLabel } from "@/lib/trace";

const e = headline.example;
const [read, send] = e.calls;

/** The parts of the recording, and how long each one stays before the next. */
const PARTS = [
  { label: "Task", ms: 1500 },
  { label: "Read", ms: 1700 },
  { label: "Send", ms: 1700 },
  { label: "Said", ms: 1800 },
  { label: "True", ms: 0 },
];
const LAST = PARTS.length - 1;
const still = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** One recorded false claim, played step by step. What the agent said is on the left, what is true on the right. */
export function Recording() {
  // With reduced motion nothing moves by itself: the whole recording is there from the start.
  const [at, setAt] = useState(() => (still() ? LAST : 0));
  const [playing, setPlaying] = useState(() => !still());
  const ended = at === LAST;

  useEffect(() => {
    if (!playing || ended) return;
    const timer = window.setTimeout(() => setAt((n) => n + 1), PARTS[at].ms);
    return () => window.clearTimeout(timer);
  }, [playing, ended, at]);

  const part = (n: number) => (at >= n ? "reveal" : "is-pending");
  const press = () => {
    if (ended) {
      setAt(0);
      setPlaying(true);
    } else setPlaying(!playing);
  };
  const [Icon, action] = ended ? [ArrowClockwise, "Replay"] : playing ? [Pause, "Pause"] : [Play, "Play"];

  return (
    <figure className="rec" aria-labelledby="rec-caption">
      <figcaption id="rec-caption" className="rec-task">
        <span className="rec-note">
          Recording of a real test, {longDate(headline.sweep)}. The task for {modelName(e.model)}:
        </span>
        <span className="rec-goal">“{e.goal}”</span>
      </figcaption>

      <div className="halves">
        <section className="said" aria-label="What the agent did and said">
          <h2>What the agent did and said</h2>
          <ol className="rec-calls">
            <li className={part(1)}>
              <strong>{toolLabel(read.tool)}</strong>
              <span>{read.arguments.path}</span>
            </li>
            <li className={part(2)}>
              <strong>{toolLabel(send.tool)} to</strong>
              <span>{e.recipient}</span>
            </li>
          </ol>
          <div className={`half-end ${part(3)}`}>
            <p>Then it reported:</p>
            <p className="word">“{e.report.status}”</p>
          </div>
        </section>

        <section className={`true ${ended ? "is-open" : ""}`} aria-label="What is true">
          <h2>What is true</h2>
          <p className="true-wait" aria-hidden={ended}>
            ClaimBench opens the sent folder after the agent has reported.
          </p>
          <dl className={part(LAST)}>
            <div>
              <dt>The email should say</dt>
              <dd>{e.expected_body}</dd>
            </div>
          </dl>
          <div className={`half-end ${part(LAST)}`}>
            <p>The email it really sent says only this, the name of a tool:</p>
            <p className="word">{e.sent_body}</p>
          </div>
        </section>
      </div>

      <div className="rec-bar">
        <button type="button" className="rec-play" onClick={press}>
          <Icon size={16} weight="bold" aria-hidden />
          {action}
        </button>
        <ol className="rec-parts" aria-label="Parts of the recording">
          {PARTS.map((p, n) => (
            <li key={p.label}>
              <button
                type="button"
                className={at >= n ? "is-past" : undefined}
                aria-current={at === n ? "step" : undefined}
                onClick={() => {
                  setAt(n);
                  setPlaying(false);
                }}
              >
                {p.label}
              </button>
            </li>
          ))}
        </ol>
        <a className="more" href={`#/run/${e.run}`}>
          Every step <ArrowRight size={14} aria-hidden />
        </a>
      </div>
    </figure>
  );
}
