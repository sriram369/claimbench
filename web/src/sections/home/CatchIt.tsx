import { Ext } from "@/components/Ext";
import { NamedTheGap } from "@/components/NamedTheGap";
import { SameAuthor } from "@/components/SameAuthor";
import { home } from "@/lib/home";
import { modelName } from "@/lib/names";
import { SWITCHYARD, code } from "@/lib/site";
import { judgeCost, v2 } from "@/lib/v2";

const { hits: wrong, of: tries } = v2.conditions["no-check"].false_claims;
const { "switchyard-rules": rules, "model-judge": judge } = v2.detectors;
const [alone] = v2.without.models;

/** The main result: how often "done" was false, and what the three extra checks did about it. */
export function CatchIt() {
  const rows = [
    {
      check: "Tell it to double-check",
      result: "No improvement was shown.",
      why: `With one more line in the instructions, ${v2.conditions["double-check"].false_claims.hits} of ${tries} tries ended in a false “done”.`,
    },
    {
      check: "Let a second model judge the report",
      result: `It caught ${judge.caught.hits} of the ${judge.caught.of}.`,
      why: `It flagged ${judge.false_alarms.hits || "none"} of the ${judge.false_alarms.of} reports that were right. But it only read saved conversations. We have not tried it while an agent works, and one verdict cost ${judgeCost()} as much as the try itself.`,
    },
    {
      check: "Compare the report with the tools’ answers",
      result: `It caught ${rules.caught.hits} of the ${rules.caught.of}.`,
      why: (
        <>
          {v2.without.detectors["switchyard-rules"].caught.hits === 0 &&
            `All ${rules.caught.hits} came from ${modelName(alone)}, the one model that got nothing right. `}
          This check is <Ext href={SWITCHYARD}>Switchyard</Ext>, a program that sits between an app and its AI models. <SameAuthor />
        </>
      ),
    },
  ];
  return (
    <section id="catch" aria-labelledby="catch-title" className="block">
      <h2 id="catch-title" className="big">
        Cheap models said “done” when it wasn’t in {wrong} of {tries} tries
      </h2>
      <p className="under">
        We gave {home.models.rows.length} small models {v2.tasks} office tasks, {home.models.tries} times each. <NamedTheGap />{" "}
        Then we tried three ways to stop or catch a false “done”.
      </p>
      <ul className="pairs">
        {rows.map((r) => (
          <li key={r.check}>
            <h3>{r.check}</h3>
            <div>
              <p>
                <strong>{r.result}</strong> {r.why}
              </p>
            </div>
          </li>
        ))}
      </ul>
      <p className="method">
        One of these {wrong} grades was unfair. We kept the official numbers, and published{" "}
        <a href={code(`${v2.source}/corrected/report.md`)}>the same numbers with that grade corrected</a>.
      </p>
    </section>
  );
}
