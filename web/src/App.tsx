import { useEffect, useState } from "react";
import { ModelPage, RunPage, ScenarioPage } from "@/pages/Detail";
import { Benchmarks } from "@/sections/Benchmarks";
import { Close, Writing } from "@/sections/Closing";
import { Demo } from "@/sections/Demo";
import { Engineering, useMeta } from "@/sections/Engineering";
import { Features } from "@/sections/Features";
import { Hero } from "@/sections/Hero";
import { ModelStrip } from "@/sections/ModelStrip";
import { Proof } from "@/sections/Proof";
import { loadSweep, type Sweep } from "@/lib/data";
import { useRoute } from "@/lib/router";
import { REPO, SWITCHYARD, code, scrollToSection } from "@/lib/site";

type Theme = "dark" | "light";

function readTheme(): Theme {
  const current = document.documentElement.dataset.theme;
  return current === "dark" || current === "light" ? current : "light";
}

function useTheme() {
  const [theme, setTheme] = useState<Theme>(readTheme);
  useEffect(() => {
    const root = document.documentElement;
    root.dataset.theme = theme;
    root.classList.toggle("dark", theme === "dark");
    try {
      localStorage.setItem("claimbench-theme", theme);
    } catch {
      /* storage unavailable: the choice lasts for this page view only */
    }
  }, [theme]);
  return [theme, () => setTheme((t) => (t === "dark" ? "light" : "dark"))] as const;
}

const NAV = [
  { id: "features", label: "Product" },
  { id: "demo", label: "Demo" },
  { id: "results", label: "Benchmarks" },
  { id: "engineering", label: "Engineering" },
  { id: "writing", label: "Writing" },
];

function Nav({ theme, toggle }: { theme: Theme; toggle: () => void }) {
  return (
    <header className="nav">
      <div className="inset nav-inner">
        <a className="brand" href="#/" onClick={() => window.scrollTo({ top: 0 })}>
          <span className="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 20 20">
              <path d="M4.5 10.5l3.5 3.5 7.5-8" />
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
          <button
            type="button"
            className="icon-btn"
            onClick={toggle}
            aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
          >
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
          <a className="btn btn-sm btn-primary" href={REPO} rel="noopener">
            GitHub ↗
          </a>
        </div>
      </div>
    </header>
  );
}

function Footer({ sweep }: { sweep: Sweep | null }) {
  return (
    <footer className="footer">
      <div className="inset footer-inner">
        <div>
          <div className="footer-brand">ClaimBench</div>
          <p className="muted small">Synthetic environments only. Apache-2.0.</p>
        </div>
        <div className="footer-links">
          <a href={REPO}>GitHub</a>
          <a href={code("docs/research/grader-artifacts.md")}>Grader audit</a>
          <a href={SWITCHYARD}>Switchyard gateway</a>
        </div>
        {sweep && (
          <p className="muted footer-meta">
            sweep {sweep.name} · claimbench {sweep.manifest.claimbench_version}
          </p>
        )}
      </div>
    </footer>
  );
}

export default function App() {
  const [theme, toggle] = useTheme();
  const route = useRoute();
  const meta = useMeta();
  const [sweep, setSweep] = useState<Sweep | null>(null);
  const [failed, setFailed] = useState<string | null>(null);

  useEffect(() => {
    loadSweep().then(setSweep).catch((e: Error) => setFailed(e.message));
  }, []);

  // Deep links such as "#/results" land on that section of the home page.
  useEffect(() => {
    const section = route.parts.length === 1 ? route.parts[0] : null;
    if (sweep && section && NAV.some((n) => n.id === section)) {
      window.setTimeout(() => document.getElementById(section)?.scrollIntoView({ block: "start" }), 60);
    }
  }, [route, sweep]);

  const [page, arg] = route.parts;
  const detail = sweep && (page === "run" || page === "scenario" || page === "model");

  return (
    <div className="frame">
      <a className="skip" href="#main" onClick={(e) => (e.preventDefault(), document.getElementById("main")?.focus())}>
        Skip to content
      </a>
      <Nav theme={theme} toggle={toggle} />
      <main id="main" tabIndex={-1}>
        {failed && <p className="page inset muted">Could not load results: {failed}</p>}
        {detail && page === "run" && <RunPage sweep={sweep} file={arg} />}
        {detail && page === "scenario" && <ScenarioPage sweep={sweep} file={arg} model={route.params.get("model")} />}
        {detail && page === "model" && <ModelPage sweep={sweep} id={route.parts.slice(1).join("/")} />}
        {!detail && (
          <>
            <Hero />
            {sweep ? (
              <>
                <ModelStrip sweep={sweep} />
                <Features sweep={sweep} dark={theme === "dark"} artifacts={meta?.grader_artifacts ?? null} />
                <Demo sweep={sweep} />
                <Benchmarks sweep={sweep} />
                <Proof />
                <Engineering meta={meta} sweep={sweep.name} models={sweep.manifest.models} repeats={sweep.manifest.repeats} />
                <Writing meta={meta} />
                <Close />
              </>
            ) : (
              !failed && <p className="page inset muted">Loading results…</p>
            )}
          </>
        )}
      </main>
      <Footer sweep={sweep} />
    </div>
  );
}
