import { ArrowRight } from "@phosphor-icons/react";
import { Cmd } from "@/components/Cmd";
import { RUN } from "@/components/TryCommands";
import { home } from "@/lib/home";

const tasks = home.sample.lines.filter((line) => /^(met |MISS)/.test(line)).map((line) => line.split(/\s+/));
const right = tasks.filter(([met]) => met === "met").length;

/** The command and what it prints. Both come from a real run of the sample agent. */
export function YourAgent() {
  return (
    <section id="own" aria-labelledby="own-title" className="block own">
      <div className="own-text">
        <h2 id="own-title" className="big">
          Test your own agent
        </h2>
        <p className="under">
          Wrap it in a small Python file and run {tasks.length} office tasks. It runs on your computer. You pay only for your agent’s own model.
        </p>
        <Cmd command={`${RUN} ${home.sample.command}`} breakAt={`claimbench ${home.sample.command}`} />
        <a className="more" href="#/try">
          Set it up in three steps <ArrowRight size={14} aria-hidden />
        </a>
      </div>
      <figure className="own-report">
        <figcaption>
          The report for our sample agent. It says <q>completed</q> {tasks.length} times. <strong>It was right {right === 1 ? "once" : `${right} times`}.</strong>
        </figcaption>
        <ol>
          {tasks.map(([met, number, outcome, file]) => (
            <li key={number} className={met === "met" ? "is-met" : undefined}>
              <span>{met}</span>
              <span>{number}</span>
              <span>{outcome}</span>
              <span className="own-file">{file.replace(".json", "")}</span>
            </li>
          ))}
        </ol>
      </figure>
    </section>
  );
}
