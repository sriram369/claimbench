import { Cmd } from "@/components/Cmd";
import { SystemDiagram, SystemDiagramVertical } from "@/components/SystemDiagram";
import { REPO, scrollToSection } from "@/lib/site";

export function Hero() {
  return (
    <section className="hero" aria-labelledby="hero-title">
      <div className="column">
        <h1 id="hero-title" className="display h1">
          Agents say “done.” ClaimBench checks.
        </h1>
        <p className="lead">
          ClaimBench is an open benchmark that runs tool-using AI agents in a synthetic world and grades what they actually
          did, not what they reported.
        </p>
        <p className="lead-muted">
          Catch false completion claims, blocked actions and unsafe retries before your users do, with every step on the
          record.
        </p>
        <div className="hero-actions">
          <button type="button" className="btn btn-primary" onClick={() => scrollToSection("demo")}>
            Watch a real run
          </button>
          <a className="btn" href={REPO} rel="noopener">
            View on GitHub
          </a>
          <Cmd />
        </div>
      </div>
      <div className="inset">
        <div className="diagram-wrap">
          <SystemDiagram />
          <SystemDiagramVertical />
        </div>
      </div>
    </section>
  );
}
