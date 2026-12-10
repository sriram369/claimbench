import { ArrowRight, GithubLogo } from "@phosphor-icons/react";
import { AgentPrompt } from "@/components/AgentPrompt";
import { TryCommands } from "@/components/TryCommands";
import { SystemDiagram, SystemDiagramVertical } from "@/components/SystemDiagram";
import { REPO, scrollToSection } from "@/lib/site";

export function Hero() {
  return (
    <section aria-labelledby="hero-title" className="hero g">
      <h1 id="hero-title" className="h1">
        Agents say “done.” ClaimBench checks.
      </h1>
      <p className="lede">
        ClaimBench is an open benchmark that runs tool-using AI agents in a synthetic world and grades what they actually
        did.
      </p>
      <p className="lede-2">
        Every completion claim is checked against the final state, the permission log and the trace, so false claims,
        blocked actions and unsafe retries show up before your users find them.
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
      <div className="diagram-wrap">
        <SystemDiagram />
        <SystemDiagramVertical />
      </div>
    </section>
  );
}
