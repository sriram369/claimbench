import { ArrowRight } from "@phosphor-icons/react";
import { home } from "@/lib/home";
import { modelName } from "@/lib/names";

const s = home.tool_story;

/** One mistake of ours, in the same two halves as the recording: this time our own tool made the false claim. */
export function ToolStory() {
  return (
    <section id="wrong" aria-labelledby="wrong-title" className="block">
      <h2 id="wrong-title" className="big">
        Our own tool said “ok”. It wasn’t.
      </h2>
      <div className="halves story-halves">
        <div className="said">
          <h3>What our mail tool said</h3>
          <p className="story-ask">
            {modelName(s.model)} asked for the mail in <code>{s.asked}</code>.
          </p>
          <div className="half-end">
            <p className="word">“ok”</p>
            <p>{s.answer.length === 0 ? "And an empty list, as if there were no mail." : `And ${s.answer.length} emails.`}</p>
          </div>
        </div>
        <div className="true is-open">
          <h3>What was in the folder</h3>
          <p className="story-ask">
            Our tool knew the folder only as <code>{s.missed.folder}</code>. This was in it:
          </p>
          <div className="half-end">
            <p className="story-mail">{s.missed.body}</p>
          </div>
        </div>
      </div>
      <div className="trust-notes">
        <p>
          The model never saw that email. It booked {s.booked.title} at {s.booked.start}, said “completed”, and we marked it down for a mistake
          that was partly ours.
        </p>
        <p>
          We left the published results as they were and said so. Then we tried wrong arguments on every tool, and fixed each one that answered
          “ok”.
        </p>
        <a className="more" href="#/wrong">
          What else went wrong <ArrowRight size={14} aria-hidden />
        </a>
      </div>
    </section>
  );
}
