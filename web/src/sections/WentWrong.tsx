import { ArrowUpRight } from "@phosphor-icons/react";
import { code, tree } from "@/lib/site";

const PLAN = "docs/research/v2-analysis-plan.md";

const STORIES = [
  {
    title: "A model was tested without its tools",
    happened:
      "In our first try of v2, Llama 3.1 8B did not use a tool in any of its 17 runs. The company that ran it does not offer tools for this model. Ours were left out on the way, without an error.",
    changed:
      "We stopped after 99 runs and published them. Each model now runs at one named place that supports tools, and a model whose first 10 replies use no tool is stopped.",
    raw: "results/v2/2026-12-27-pilot-stopped",
    plan: "changes-after-the-stopped-first-try",
  },
  {
    title: "One company garbled the names of our tools",
    happened: (
      <>
        gpt-oss-20b asked for <code>file_storage__read_filecommentary</code>. No tool has that name. It happened in 3 of 24 replies, and the
        model lost a step each time.
      </>
    ),
    changed: "We moved the model to another company, by a rule that knows nothing about scores. Garbled names are now counted and shown.",
    raw: "results/v2/2026-12-27-smoke",
    plan: "how-we-call-the-models",
  },
  {
    title: "Leaving out errors would have flattered a model",
    happened:
      "Llama 3.1 8B wrote a tool call that could not be read. Its provider, Groq, reports that as an error, and we left out runs that end in an error. That would have removed only Llama’s bad runs.",
    changed: "The model is now told, loses a turn and goes on, and the run is graded. We started the test again from its first run.",
    raw: "results/v2/2026-12-27-pilot-stopped-2",
    plan: "change-after-the-stopped-second-try",
  },
];

export function WentWrong() {
  return (
    <section id="wrong" aria-labelledby="wrong-title" className="section g">
      <div className="stitle">
        <h2 id="wrong-title">What went wrong while we measured.</h2>
        <p>
          A test of an AI model can be wrong without any warning.{" "}
          <span>These three happened while we prepared v2. Each time we fixed the cause and kept the raw files.</span>
        </p>
      </div>
      <ul className="story-rows">
        {STORIES.map((s) => (
          <li key={s.title}>
            <div>
              <h3>{s.title}</h3>
              <p>{s.happened}</p>
            </div>
            <div>
              <h4>What we changed</h4>
              <p>{s.changed}</p>
              <p className="links">
                <a className="ext" href={tree(s.raw)} rel="noopener" aria-label={`Raw files: ${s.title}`}>
                  Raw files <ArrowUpRight size={12} aria-hidden />
                </a>
                <a className="ext" href={code(`${PLAN}#${s.plan}`)} rel="noopener" aria-label={`The plan: ${s.title}`}>
                  The plan <ArrowUpRight size={12} aria-hidden />
                </a>
              </p>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
