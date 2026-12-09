import { useEffect, useState } from "react";
import { CodeBlock } from "@/components/ui/code-block";
import { load } from "@/lib/data";
import { code, REPO, SWITCHYARD, tree } from "@/lib/site";

export type Meta = {
  commit: string;
  tests: number;
  scenarios: number;
  schema_version: string;
  adrs: { path: string; title: string }[];
  research: { path: string; title: string }[];
  grader_artifacts: number;
};

const REPRODUCE = (sweep: string, models: string[], repeats: number) => `git clone ${REPO} && cd claimbench
make setup                     # venv + dev install
make check                     # lint, types, tests (offline)

export OPENROUTER_API_KEY=...  # or CLAIMBENCH_BASE_URL for any OpenAI-compatible gateway
claimbench sweep --repeats ${repeats} --out results/${sweep} \\
  --models ${models.join(",")}
python scripts/results_table.py results/${sweep}`;

export function Engineering({
  sweep,
  models,
  repeats,
  perfect,
}: {
  sweep: string;
  models: string[];
  repeats: number;
  perfect: number;
}) {
  const [meta, setMeta] = useState<Meta | null>(null);
  useEffect(() => {
    load<Meta>("meta.json").then(setMeta).catch(() => setMeta(null));
  }, []);

  return (
    <section id="engineering" className="band" aria-labelledby="engineering-title">
      <div className="wrap">
        <header className="band-head">
          <p className="eyebrow">Engineering</p>
          <h2 id="engineering-title" className="band-title">Built to be checked, not trusted.</h2>
          <p className="band-lede">
            Everything on this page is computed from files in the repository. Here is how it is put together and how to
            reproduce it.
          </p>
        </header>

        <div className="eng-grid">
          <article className="eng-card">
            <h3>Tested like a product</h3>
            <ul className="eng-facts">
              <li>
                <strong>{meta?.tests ?? "…"}</strong> tests: unit, integration, end to end, all offline
              </li>
              <li>
                <strong>{meta?.scenarios ?? "…"}</strong> scenarios, each with a scripted reference agent that CI must grade
                correctly
              </li>
              <li>Same seed gives a byte-identical trace, checked from a clean wheel install</li>
            </ul>
            <a href={`${REPO}/actions`} rel="noopener">
              CI runs <span aria-hidden="true">↗</span>
            </a>
          </article>

          <article className="eng-card">
            <h3>The grader was audited first</h3>
            <p>
              Before publishing, every miss was read by hand. That found <strong>{meta?.grader_artifacts ?? "…"}</strong> grader
              and scenario defects, from answer leaks to exact-match checks on free text. All fixed; the first sweep was
              discarded.
            </p>
            <a href={code("docs/research/grader-artifacts.md")} rel="noopener">
              The full list <span aria-hidden="true">↗</span>
            </a>
          </article>

          <article className="eng-card">
            <h3>Design records</h3>
            <ul className="eng-links">
              {(meta?.adrs ?? []).map((adr) => (
                <li key={adr.path}>
                  <a href={code(adr.path)} rel="noopener">
                    {adr.title}
                  </a>
                </li>
              ))}
              {(meta?.research ?? []).map((note) => (
                <li key={note.path}>
                  <a href={code(note.path)} rel="noopener">
                    {note.title}
                  </a>
                </li>
              ))}
            </ul>
          </article>

          <article className="eng-card">
            <h3>Architecture</h3>
            <p>
              Portable scenario schema {meta ? `v${meta.schema_version}` : ""}, a deterministic runtime with resource-scoped
              permissions and failure injection, synthetic email, file and calendar environments, a state-grounded evaluator,
              and a standard-library model adapter.
            </p>
            <a href={tree("src/claimbench")} rel="noopener">
              src/claimbench <span aria-hidden="true">↗</span>
            </a>
          </article>

          <article className="eng-card">
            <h3>Runs through Switchyard</h3>
            <p>
              The adapter speaks the OpenAI-compatible API, so <a href={SWITCHYARD}>Switchyard</a>, the companion LLM gateway,
              can route, cache, fall back and meter spend for every benchmark call with no code change.
            </p>
            <a href={SWITCHYARD} rel="noopener">
              Switchyard <span aria-hidden="true">↗</span>
            </a>
          </article>

          <article className="eng-card">
            <h3>Honest limits</h3>
            <p>
              Twelve scenarios is a small corpus and {perfect} models scored perfectly on it. The harness and the method are the
              contribution today; harder, longer scenarios are next.
            </p>
            <a href={code("README.md#project-status")} rel="noopener">
              Status <span aria-hidden="true">↗</span>
            </a>
          </article>
        </div>

        <div className="eng-code">
          <h3>Reproduce every number on this page</h3>
          <CodeBlock code={REPRODUCE(sweep, models, repeats)} language="bash" filename="terminal" copyable />
          {meta && (
            <p className="muted small">
              Built from commit <a href={`${REPO}/commit/${meta.commit}`}>{meta.commit.slice(0, 7)}</a>.
            </p>
          )}
        </div>
      </div>
    </section>
  );
}
