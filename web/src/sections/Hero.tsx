import { ArrowRight, GithubLogo } from "@phosphor-icons/react";
import { ClaimVsReality } from "@/components/ClaimVsReality";
import headline from "@/data/headline.json";
import { REPO, scrollToSection } from "@/lib/site";

/** The first screen answers three questions in plain words: the problem, what this does, what it found. */
export function Hero({ dark }: { dark: boolean }) {
  const h = headline;
  return (
    <section aria-labelledby="hero-title" className="hero g">
      <h1 id="hero-title" className="h1">
        AI agents say “done” when they are not. ClaimBench checks.
      </h1>
      <div className="lede">
        <p>
          An AI agent is a program that does tasks for you. Sometimes it says the job is finished when it is
          not.
        </p>
        <p>
          ClaimBench is a free testing tool. It gives an agent a practice task, then opens the practice inbox, files and
          calendar to see if what the agent said is true.
        </p>
      </div>
      <ClaimVsReality dark={dark} />
      <h2 className="found-title">What we found</h2>
      <ul className="found">
        <li className="is-key">
          <strong>{h.false_claims} false claims caught</strong>
          <span>
            Said “done”, but the work was wrong. All {h.false_claims} by Llama 3.1 8B. Our rule missed at least{" "}
            {h.missed_false_claims.length} more, by another model.
          </span>
        </li>
        <li>
          <strong>
            {h.correct_runs} of {h.scored_runs}
          </strong>
          <span>
            tries were done right. {h.models} AI models, {h.scenarios} tasks, {h.repeats} tries each. {h.provider_errors} of
            those hit a provider error and were not counted.
          </span>
        </li>
        <li>
          <strong>
            {h.perfect_models} of {h.models}
          </strong>
          <span>models got everything right. These first tasks are too easy; harder ones come next.</span>
        </li>
      </ul>
      <div className="cta">
        <button type="button" className="btn btn-primary" onClick={() => scrollToSection("demo")}>
          Watch that false claim
          <ArrowRight size={14} weight="bold" aria-hidden />
        </button>
        <a className="btn btn-secondary" href={REPO} rel="noopener">
          <GithubLogo size={16} aria-hidden />
          View on GitHub
        </a>
      </div>
    </section>
  );
}
