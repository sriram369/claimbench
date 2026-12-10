import { useEffect, useState } from "react";
import { ArrowUpRight, GithubLogo, Moon, SealCheck, Sun } from "@phosphor-icons/react";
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

function useTheme() {
  const read = (): Theme => (document.documentElement.dataset.theme === "dark" ? "dark" : "light");
  const [theme, setTheme] = useState<Theme>(read);
  useEffect(() => {
    // theme.js keeps following the OS until the visitor picks; mirror its changes here.
    const observer = new MutationObserver(() => setTheme(read()));
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    return () => observer.disconnect();
  }, []);
  const toggle = () => {
    const next: Theme = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try {
      localStorage.setItem("cb-theme", next);
    } catch {
      /* Private mode: the choice lasts for this page view only. */
    }
  };
  return [theme, toggle] as const;
}

const NAV = [
  { id: "demo", label: "Demo" },
  { id: "results", label: "Benchmarks" },
  { id: "engineering", label: "Engineering" },
];

export function Wordmark() {
  return (
    <a className="wordmark" href="#/" onClick={() => window.scrollTo({ top: 0 })}>
      <SealCheck size={20} weight="bold" aria-hidden />
      claimbench
    </a>
  );
}

function Nav({ theme, toggle }: { theme: Theme; toggle: () => void }) {
  return (
    <header className="nav">
      <nav aria-label="Main" className="nav-inner g">
        <Wordmark />
        <div className="nav-right">
          <ul className="nav-links">
            {NAV.map((item) => (
              <li key={item.id}>
                <button type="button" onClick={() => scrollToSection(item.id)}>
                  {item.label}
                </button>
              </li>
            ))}
          </ul>
          <button type="button" className="icon-btn" onClick={toggle} aria-label="Switch between light and dark theme">
            {theme === "dark" ? <Sun size={16} aria-hidden /> : <Moon size={16} aria-hidden />}
          </button>
          <a className="icon-btn" href={REPO} rel="noopener" aria-label="ClaimBench on GitHub">
            <GithubLogo size={18} aria-hidden />
          </a>
        </div>
      </nav>
    </header>
  );
}

function Footer({ sweep }: { sweep: Sweep | null }) {
  const cols = [
    {
      title: "Project",
      links: [
        { href: REPO, label: "GitHub" },
        { href: code("docs/research/grader-artifacts.md"), label: "Grader audit" },
        { href: code("LICENSE"), label: "Apache-2.0 license" },
      ],
    },
    { title: "Related", links: [{ href: SWITCHYARD, label: "Switchyard" }] },
  ];
  return (
    <footer className="footer g">
      <div className="footer-grid">
        <div className="footer-about">
          <Wordmark />
          <p>
            An open benchmark that grades tool-using agents against authoritative state.
            {sweep ? ` Sweep ${sweep.name}, ClaimBench ${sweep.manifest.claimbench_version}.` : ""}
          </p>
        </div>
        {cols.map((col) => (
          <div key={col.title}>
            <h2>{col.title}</h2>
            <ul>
              {col.links.map((link) => (
                <li key={link.label}>
                  <a href={link.href} rel="noopener">
                    {link.label}
                    <ArrowUpRight size={12} aria-hidden />
                  </a>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <p className="footer-note">Switchyard, an OpenAI-compatible LLM gateway, is a sibling project by the same author.</p>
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
    const known = ["features", "demo", "results", "proof", "engineering", "writing"];
    if (sweep && section && known.includes(section)) {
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
        {failed && <p className="page g muted">Could not load results: {failed}</p>}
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
                <Engineering meta={meta} sweep={sweep.name} />
                <Writing meta={meta} />
                <Close />
              </>
            ) : (
              !failed && <p className="page g muted">Loading results…</p>
            )}
          </>
        )}
      </main>
      <Footer sweep={sweep} />
    </div>
  );
}
