import { useEffect, useMemo, useState } from "react";
import { ModelPage, RunPage, ScenarioPage } from "@/pages/Detail";
import { Demo } from "@/sections/Demo";
import { Engineering } from "@/sections/Engineering";
import { Hero } from "@/sections/Hero";
import { Inside } from "@/sections/Inside";
import { Problem } from "@/sections/Problem";
import { Results } from "@/sections/Results";
import { loadSweep, modelRows, type Sweep } from "@/lib/data";
import { useRoute } from "@/lib/router";
import { REPO, SWITCHYARD, scrollToSection } from "@/lib/site";

function readTheme(): "dark" | "light" {
  try {
    const saved = localStorage.getItem("claimbench-theme");
    if (saved === "dark" || saved === "light") return saved;
  } catch {
    /* storage unavailable: fall back to the system preference */
  }
  return window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
}

function useTheme() {
  const [theme, setTheme] = useState(readTheme);
  useEffect(() => {
    const root = document.documentElement;
    root.dataset.theme = theme;
    root.classList.toggle("dark", theme === "dark");
    try {
      localStorage.setItem("claimbench-theme", theme);
    } catch {
      /* ignore */
    }
  }, [theme]);
  return [theme, () => setTheme((t) => (t === "dark" ? "light" : "dark"))] as const;
}

const NAV = [
  { id: "inside", label: "How it works" },
  { id: "demo", label: "Demo" },
  { id: "results", label: "Results" },
  { id: "engineering", label: "Engineering" },
];

function Nav({ theme, toggle }: { theme: string; toggle: () => void }) {
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);
  return (
    <header className={`nav${scrolled ? " nav-solid" : ""}`}>
      <div className="wrap nav-inner">
        <a className="brand" href="#/" onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}>
          <span className="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 20 20">
              <path d="M5 10.5l3 3L15 6.5" />
            </svg>
          </span>
          ClaimBench
        </a>
        <nav className="nav-links" aria-label="Sections">
          {NAV.map((item) => (
            <button key={item.id} type="button" onClick={() => scrollToSection(item.id)}>
              {item.label}
            </button>
          ))}
        </nav>
        <div className="nav-actions">
          <button type="button" className="theme-toggle" onClick={toggle} aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}>
            {theme === "dark" ? (
              <svg viewBox="0 0 20 20" aria-hidden="true">
                <circle cx="10" cy="10" r="3.6" />
                <path d="M10 2.5v2M10 15.5v2M2.5 10h2M15.5 10h2M4.7 4.7l1.4 1.4M13.9 13.9l1.4 1.4M4.7 15.3l1.4-1.4M13.9 6.1l1.4-1.4" />
              </svg>
            ) : (
              <svg viewBox="0 0 20 20" aria-hidden="true">
                <path d="M15.5 12.4A6.5 6.5 0 0 1 7.6 4.5a6.5 6.5 0 1 0 7.9 7.9z" />
              </svg>
            )}
          </button>
          <a className="nav-github" href={REPO} rel="noopener">
            GitHub
          </a>
        </div>
      </div>
    </header>
  );
}

function Footer({ sweep }: { sweep: Sweep | null }) {
  return (
    <footer className="footer">
      <div className="wrap footer-inner">
        <div>
          <div className="footer-brand">ClaimBench</div>
          <p className="muted small">Synthetic environments only. Apache-2.0.</p>
        </div>
        <div className="footer-links">
          <a href={REPO}>GitHub</a>
          <a href={`${REPO}/blob/main/docs/research/grader-artifacts.md`}>Grader audit</a>
          <a href={SWITCHYARD}>Switchyard gateway</a>
        </div>
        {sweep && (
          <p className="muted small footer-meta">
            Sweep {sweep.name} · ClaimBench {sweep.manifest.claimbench_version}
          </p>
        )}
      </div>
    </footer>
  );
}

export default function App() {
  const [theme, toggle] = useTheme();
  const route = useRoute();
  const [sweep, setSweep] = useState<Sweep | null>(null);
  const [failed, setFailed] = useState<string | null>(null);

  useEffect(() => {
    loadSweep().then(setSweep).catch((e: Error) => setFailed(e.message));
  }, []);

  // "#/results" and similar deep links land on the home page section.
  useEffect(() => {
    const section = route.parts.length === 1 ? route.parts[0] : null;
    if (sweep && section && NAV.some((n) => n.id === section)) {
      window.setTimeout(() => document.getElementById(section)?.scrollIntoView({ block: "start" }), 50);
    }
  }, [route, sweep]);

  const perfect = useMemo(
    () => (sweep ? modelRows(sweep.summary).filter((r) => r.scored_runs && r.expected_met === r.scored_runs).length : 0),
    [sweep],
  );

  const [page, arg] = route.parts;
  const detail = sweep && (page === "run" || page === "scenario" || page === "model");

  return (
    <>
      <a className="skip" href="#main" onClick={(e) => (e.preventDefault(), document.getElementById("main")?.focus())}>
        Skip to content
      </a>
      <Nav theme={theme} toggle={toggle} />
      <main id="main" tabIndex={-1}>
        {failed && <p className="page wrap muted">Could not load results: {failed}</p>}
        {detail && page === "run" && <RunPage sweep={sweep} file={arg} />}
        {detail && page === "scenario" && <ScenarioPage sweep={sweep} file={arg} model={route.params.get("model")} />}
        {detail && page === "model" && <ModelPage sweep={sweep} id={route.parts.slice(1).join("/")} />}
        {!detail && (
          <>
            <Hero dark={theme === "dark"} />
            <Inside />
            <Problem />
            {sweep ? (
              <>
                <Demo sweep={sweep} />
                <Results sweep={sweep} />
                <Engineering sweep={sweep.name} models={sweep.manifest.models} repeats={sweep.manifest.repeats} perfect={perfect} />
              </>
            ) : (
              !failed && <p className="page wrap muted">Loading results…</p>
            )}
          </>
        )}
      </main>
      <Footer sweep={sweep} />
    </>
  );
}
