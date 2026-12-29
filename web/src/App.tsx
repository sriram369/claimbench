import { useEffect, useState } from "react";
import { ArrowUpRight, GithubLogo, Moon, SealCheck, Sun } from "@phosphor-icons/react";
import { Menu } from "@/components/Menu";
import { ModelPage, RunPage, ScenarioPage } from "@/pages/Detail";
import { AboutPage } from "@/pages/About";
import { HomePage } from "@/pages/Home";
import { RecordingsPage, ResultsPage, TryPage, WrongPage } from "@/pages/More";
import { loadSweep, type Sweep } from "@/lib/data";
import { useMeta } from "@/lib/meta";
import { useRoute } from "@/lib/router";
import { REPO, SWITCHYARD, code } from "@/lib/site";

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
  { page: "results", label: "Results" },
  { page: "recordings", label: "Recordings" },
  { page: "about", label: "How it works" },
];

/** Each address and the page it is on. An address that is not a page's own name scrolls to that section,
    so links to the sections of the old, longer home page still work. */
const PAGES: Record<string, string> = {
  results: "results",
  limits: "results",
  loop: "results",
  recordings: "recordings",
  demo: "recordings",
  wrong: "wrong",
  proof: "wrong",
  try: "try",
  own: "try",
  about: "about",
  how: "about",
  engineering: "about",
  story: "about",
  writing: "about",
};

export function Wordmark() {
  return (
    <a className="wordmark" href="#/" onClick={() => window.scrollTo({ top: 0 })}>
      <SealCheck size={20} weight="bold" aria-hidden />
      claimbench
    </a>
  );
}

function Nav({ theme, toggle, page }: { theme: Theme; toggle: () => void; page?: string }) {
  return (
    <header className="nav">
      <nav aria-label="Main" className="nav-inner wide">
        <Wordmark />
        <div className="nav-right">
          <ul className="nav-links">
            {NAV.map((item) => (
              <li key={item.page}>
                <a href={`#/${item.page}`} aria-current={page === item.page ? "page" : undefined}>
                  {item.label}
                </a>
              </li>
            ))}
          </ul>
          <button type="button" className="icon-btn" onClick={toggle} aria-label="Switch between light and dark theme">
            {theme === "dark" ? <Sun size={16} aria-hidden /> : <Moon size={16} aria-hidden />}
          </button>
          <a className="icon-btn" href={REPO} rel="noopener" aria-label="ClaimBench on GitHub">
            <GithubLogo size={18} aria-hidden />
          </a>
          <a className="btn btn-primary" href="#/try">
            Test your agent
          </a>
          <Menu>
            {(go) => (
              <>
                {NAV.map((item) => (
                  <li key={item.page}>
                    <a href={`#/${item.page}`} aria-current={page === item.page ? "page" : undefined} onClick={go}>
                      {item.label}
                    </a>
                  </li>
                ))}
                {/* On a phone, these two are only here. The header has no room for them. */}
                <li className="menu-phone">
                  <a href={REPO} rel="noopener">
                    GitHub <GithubLogo size={18} aria-hidden />
                  </a>
                </li>
                <li className="menu-phone">
                  <button type="button" onClick={toggle}>
                    {theme === "dark" ? "Use the light theme" : "Use the dark theme"} {theme === "dark" ? <Sun size={18} aria-hidden /> : <Moon size={18} aria-hidden />}
                  </button>
                </li>
              </>
            )}
          </Menu>
        </div>
      </nav>
    </header>
  );
}

function Footer() {
  const cols = [
    {
      title: "Project",
      links: [
        { href: "#/results", label: "Results" },
        { href: "#/recordings", label: "Recordings" },
        { href: "#/about", label: "How it works" },
        { href: "#/wrong", label: "What we got wrong" },
        { href: "#/story", label: "From v1 to v2" },
        { href: "#/writing", label: "Writing" },
        { href: REPO, label: "GitHub" },
        { href: code("docs/research/grader-artifacts.md"), label: "Grader audit" },
        { href: code("LICENSE"), label: "Apache-2.0 license" },
      ],
    },
  ];
  return (
    <footer className="footer">
      <div className="footer-grid wide">
        <div className="footer-about">
          <Wordmark />
          <p>A free tool that checks whether AI agents really did what they say they did.</p>
        </div>
        {cols.map((col) => (
          <div key={col.title}>
            <h2>{col.title}</h2>
            <ul>
              {col.links.map((link) => (
                <li key={link.label}>
                  <a href={link.href} rel="noopener">
                    {link.label}
                    {link.href.startsWith("http") && <ArrowUpRight size={12} aria-hidden />}
                  </a>
                </li>
              ))}
            </ul>
          </div>
        ))}
        <div className="footer-sibling">
          <h2>Sibling project</h2>
          <ul>
            <li>
              <a href={SWITCHYARD} rel="noopener">
                Switchyard
                <ArrowUpRight size={12} aria-hidden />
              </a>
            </li>
          </ul>
          <p>Sits between an app and its AI models, and switches to another model when one fails.</p>
        </div>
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

  const [name, arg] = route.parts;
  const page = PAGES[name];
  const detail = name === "run" || name === "scenario" || name === "model";
  const home = !page && !detail;

  useEffect(() => {
    if (sweep && page && page !== name) {
      window.setTimeout(() => document.getElementById(name)?.scrollIntoView({ block: "start" }), 60);
    }
  }, [route, name, page, sweep]);

  return (
    <div className="frame">
      <a className="skip" href="#main" onClick={(e) => (e.preventDefault(), document.getElementById("main")?.focus())}>
        Skip to content
      </a>
      <Nav theme={theme} toggle={toggle} page={page} />
      <main id="main" tabIndex={-1}>
        {home && <HomePage />}
        {!home && failed && <p className="wide loading">Could not load results: {failed}</p>}
        {!home && !failed && !sweep && <p className="wide loading">Loading results…</p>}
        {sweep && name === "run" && <RunPage sweep={sweep} file={arg} />}
        {sweep && name === "scenario" && <ScenarioPage sweep={sweep} file={arg} model={route.params.get("model")} />}
        {sweep && name === "model" && <ModelPage sweep={sweep} id={route.parts.slice(1).join("/")} />}
        {sweep && page === "results" && <ResultsPage sweep={sweep} />}
        {sweep && page === "recordings" && <RecordingsPage sweep={sweep} />}
        {sweep && page === "wrong" && <WrongPage meta={meta} />}
        {sweep && page === "try" && <TryPage />}
        {sweep && page === "about" && <AboutPage meta={meta} sweep={sweep.name} />}
      </main>
      <Footer />
    </div>
  );
}
