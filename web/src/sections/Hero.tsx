import { FlutedGlass } from "@/components/FlutedGlass";
import { Button } from "@/components/ui/button";
import { REPO, scrollToSection } from "@/lib/site";

export function Hero({ dark }: { dark: boolean }) {
  return (
    <section className="hero" aria-labelledby="hero-title">
      <FlutedGlass dark={dark} className="hero-shader" />
      <div className="hero-veil" aria-hidden="true" />
      <div className="hero-inner">
        <p className="hero-kicker">Open benchmark for tool-using AI agents</p>
        <h1 id="hero-title" className="hero-title">
          Agents say “done.”
          <br />
          <em>We check.</em>
        </h1>
        <p className="hero-sub">
          ClaimBench grades AI agents on what they actually did to the world, not on what they said they did.
        </p>
        <div className="hero-cta">
          <Button variant="primary" size="lg" onClick={() => scrollToSection("demo")}>
            Watch a real run
          </Button>
          <a className="hero-link" href={REPO} rel="noopener">
            Read the code <span aria-hidden="true">→</span>
          </a>
        </div>
      </div>
      <button type="button" className="hero-scroll" onClick={() => scrollToSection("inside")} aria-label="Scroll to how it works">
        <span />
      </button>
    </section>
  );
}
