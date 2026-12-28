import { Ext } from "@/components/Ext";
import { code, tree } from "@/lib/site";

const PLAN = "docs/research/v2-analysis-plan.md";

const STORIES = [
  {
    title: "A model was tested without its tools",
    happened:
      "Llama 3.1 8B did not use a tool in any of its 17 runs. The company that ran it does not offer tools for this model. Ours were left out on the way, without an error.",
    changed:
      "We stopped after 99 runs and published them. Each model now runs at one named place that supports tools, and a model whose first 10 replies use no tool is stopped.",
    raw: "results/v2/2026-12-27-pilot-stopped",
    plan: "changes-after-the-stopped-first-try",
  },
  {
    title: "Leaving out errors would have flattered a model",
    happened:
      "Llama 3.1 8B wrote a tool call that could not be read. Its provider, Groq, reports that as an error, and we left out runs that end in an error. That would have removed only Llama’s bad runs.",
    changed: "The model is now told, loses a turn and goes on, and the run is graded. We started the test again from its first run.",
    raw: "results/v2/2026-12-27-pilot-stopped-2",
    plan: "change-after-the-stopped-second-try",
  },
  {
    title: "Our mail tool said “ok” to a folder that did not exist",
    happened: "The home page tells this one. It played a part in 2 of the 25 false claims in our pilot.",
    changed:
      "A wrong folder is now an error that names the real ones. A program then tried wrong arguments on all 19 tools, and we fixed every tool that said “ok” to one.",
    raw: "results/v2/2026-12-27-pilot",
    plan: "change-after-we-found-a-trap-in-our-own-mail-tool",
  },
];

export function WentWrong() {
  return (
    <section aria-labelledby="harder-title" className="block">
      <h2 id="harder-title" className="big">
        Three more, while we built harder tasks
      </h2>
      <ul className="pairs">
        {STORIES.map((s) => (
          <li key={s.title}>
            <h3>{s.title}</h3>
            <div>
              <p>{s.happened}</p>
              <p>
                <strong>What we changed.</strong> {s.changed}
              </p>
              <p className="links">
                <Ext href={tree(s.raw)} about={s.title}>
                  Raw files
                </Ext>
                <Ext href={code(`${PLAN}#${s.plan}`)} about={s.title}>
                  The change in our plan
                </Ext>
              </p>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
