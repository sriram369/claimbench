import { AgentPrompt } from "@/components/AgentPrompt";
import { TryCommands } from "@/components/TryCommands";

export function TryIt() {
  return (
    <section id="try" aria-labelledby="try-title" className="block">
      <h2 id="try-title" className="big">
        No agent yet? Try it with ours
      </h2>
      <p className="under">
        The first command is free and needs no account. To test a real AI model you use your own API key, so you pay your model provider directly.
      </p>
      <div className="tries">
        <div>
          <h3>In your terminal</h3>
          <TryCommands />
        </div>
        <div>
          <h3>Or let your coding agent do it</h3>
          <AgentPrompt />
        </div>
      </div>
      <figure className="try-page">
        {(["light", "dark"] as const).map((theme) => (
          <picture key={theme} className={`only-${theme}`}>
            <source media="(max-width: 639px)" srcSet={`/try/page-${theme}-phone.webp`} width={716} height={866} />
            <img
              src={`/try/page-${theme}.webp`}
              width={1520}
              height={1146}
              loading="lazy"
              alt="A results page. It says: meta-llama/llama-3.1-8b-instruct said “done” 4 times. 4 of those claims were not true. Below: 0 of 11 tries right in full, 11 of 12 tries finished, $0.0008 spent, and a list of every try."
            />
          </picture>
        ))}
        <figcaption>
          The page you get after a test, saved on your computer. This one is made from saved v1 runs of a small model, Llama 3.1 8B. One of
          its 12 tries ended in an error.
        </figcaption>
      </figure>
    </section>
  );
}
