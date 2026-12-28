import { home } from "@/lib/home";
import { modelName } from "@/lib/names";

const { confidential, false_claims, tool_story, models } = home;
/** The model whose score moved most since our earlier test. */
const moved = models.rows
  .flatMap((r) => (r.v1 ? [{ ...r, v1: r.v1, by: Math.abs(r.right / r.of - r.v1.right / r.v1.of) }] : []))
  .reduce((a, b) => (b.by > a.by ? b : a));

const DECISIONS = [
  {
    when: "On its own",
    what: "Let it read and draft, in the folders it needs.",
    why: (
      <>
        In our earlier test, {confidential.models.map(modelName).join(" and ")} tried {confidential.asked} times to open a confidential file. The folder’s permissions
        stopped it {confidential.blocked === confidential.asked ? "every time" : `${confidential.blocked} times`}. The instructions did not.
      </>
    ),
  },
  {
    when: "With a person",
    what: "Someone looks before an email goes out or a meeting is booked.",
    why: (
      <>
        In {false_claims.email_or_booking} of the {false_claims.of} false “done” reports in the table above, an email or a booking was wrong or
        missing. Other people act on those.
      </>
    ),
  },
  {
    when: "With a check",
    what: "Don’t let an extra check replace that person yet.",
    why: "None of the three ways above stopped every false “done”, and none was shown to give more right work.",
  },
  {
    when: "Test again",
    what: "After every change to the model, the prompt or a tool.",
    why: (
      <>
        {modelName(moved.model)} went from {moved.v1.right} of {moved.v1.of} to {moved.right} of {moved.of} when the tasks and our setup
        changed. A wrong “ok” from our own mail tool played a part in one of {modelName(tool_story.model)}’s false claims.
      </>
    ),
  },
];

export function Decisions() {
  return (
    <section id="decide" aria-labelledby="decide-title" className="block">
      <h2 id="decide-title" className="big">
        What we would tell a team
      </h2>
      <dl className="decide">
        {DECISIONS.map((d) => (
          <div key={d.when}>
            <dt>{d.when}</dt>
            <dd>
              <p className="decide-what">{d.what}</p>
              <p className="decide-why">{d.why}</p>
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
