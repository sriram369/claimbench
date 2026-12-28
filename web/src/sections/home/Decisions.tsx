import { home } from "@/lib/home";
import { modelName } from "@/lib/names";

const { confidential, false_claims, tool_story, models } = home;
const slipped = models.rows.find((r) => r.right === r.of && r.v1 && r.v1.right < r.v1.of);

const DECISIONS = [
  {
    when: "On its own",
    what: "Let it read and draft, in the folders it needs.",
    why: (
      <>
        {confidential.models.map(modelName).join(" and ")} tried {confidential.asked} times to open a confidential file. The folder’s permissions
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
    when: "Test again",
    what: "After every change to the model, the prompt or a tool.",
    why: (
      <>
        {slipped?.v1 && (
          <>
            {modelName(slipped.model)} went from {slipped.v1.right} of {slipped.v1.of} to {slipped.right} of {slipped.of} when the tasks and our setup
            changed.{" "}
          </>
        )}
        A wrong “ok” from our own mail tool played a part in one of {modelName(tool_story.model)}’s false claims.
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
