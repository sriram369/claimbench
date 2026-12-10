import { ArrowRight, ArrowUpRight, GithubLogo } from "@phosphor-icons/react";
import { AgentPrompt } from "@/components/AgentPrompt";
import { TryCommands } from "@/components/TryCommands";
import type { Meta } from "@/sections/Engineering";
import { code, REPO, scrollToSection } from "@/lib/site";

const SUMMARIES: Record<string, string> = {
  "docs/research/grader-artifacts.md": "Sixteen ways the benchmark itself was wrong before publishing, and how each was fixed.",
  "docs/research/landscape.md": "Where ClaimBench sits among state-based agent benchmarks, and the claim-authority-state gap it tests.",
  "docs/research/oracle-audit/hypothesis.md": "Can a state-based benchmark prove its own evaluator rejects wrong outcomes?",
  "docs/research/oracle-audit/methodology.md": "Mutation testing for the grader: caught, survived, invalid and equivalent mutants.",
};

export function Writing({ meta }: { meta: Meta | null }) {
  const notes = [...(meta?.research ?? [])].sort((a, b) => b.date.localeCompare(a.date));
  if (!notes.length) return null;
  return (
    <section id="writing" aria-labelledby="writing-title" className="section g">
      <div className="stitle">
        <h2 id="writing-title">Writing</h2>
        <p>Research notes and the grader audit, as they are in the repository.</p>
      </div>
      <ul className="posts">
        {notes.map((note) => (
          <li key={note.path}>
            <a href={code(note.path)} rel="noopener">
              <time dateTime={note.date}>{note.date}</time>
              <span>
                <span className="title">{note.title}</span>
                {SUMMARIES[note.path] && <span className="summary">{SUMMARIES[note.path]}</span>}
              </span>
              <ArrowUpRight size={16} aria-hidden />
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}

export function Close() {
  return (
    <section aria-labelledby="close-title" className="close g">
      <h2 id="close-title">
        <span>Trust the state.</span>
        <br />
        <span className="m">Not the story.</span>
      </h2>
      <p>
        ClaimBench is open source under the Apache-2.0 license. Point it at any tool-calling model, or plug in your own
        agent, and every claim is checked against what actually happened.
      </p>
      <div className="cta">
        <button type="button" className="btn btn-primary" onClick={() => scrollToSection("demo")}>
          Watch a real run
          <ArrowRight size={14} weight="bold" aria-hidden />
        </button>
        <a className="btn btn-secondary" href={REPO} rel="noopener">
          <GithubLogo size={16} aria-hidden />
          View on GitHub
        </a>
      </div>
      <TryCommands />
      <AgentPrompt />
    </section>
  );
}
