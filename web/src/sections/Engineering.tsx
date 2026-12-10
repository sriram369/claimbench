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
  research: { path: string; title: string; date: string }[];
  grader_artifacts: number;
};

export function useMeta() {
  const [meta, setMeta] = useState<Meta | null>(null);
  useEffect(() => {
    load<Meta>("meta.json").then(setMeta).catch(() => setMeta(null));
  }, []);
  return meta;
}

const reproduce = (sweep: string, models: string[], repeats: number) => `git clone ${REPO} && cd claimbench
make setup        # virtualenv + dev install
make check        # lint, types, tests: offline, no API key

export OPENROUTER_API_KEY=...
claimbench sweep --repeats ${repeats} --out results/${sweep} \\
  --models ${models.join(",")}
python scripts/results_table.py results/${sweep}`;

export function Engineering({
  meta,
  sweep,
  models,
  repeats,
}: {
  meta: Meta | null;
  sweep: string;
  models: string[];
  repeats: number;
}) {
  return (
    <section id="engineering" className="section" aria-labelledby="engineering-title">
      <div className="column">
        <p className="kicker">Engineering</p>
        <h2 id="engineering-title" className="display h2">
          Built to be checked, not trusted.
        </h2>
        <p className="pair">
          <span className="dark">Everything on this page is computed from files in the repository.</span>{" "}
          <span className="grey">Here is how it fits together, how it is tested, and how to reproduce it.</span>
        </p>

        <div className="eng">
          <article className="eng-block">
            <span className="eng-no">001</span>
            <div>
              <h3>Architecture and design records</h3>
              <p>
                A portable scenario schema (v{meta?.schema_version ?? "…"}), a deterministic runtime with resource-scoped
                permissions and failure injection, synthetic email, file and calendar environments, a state-grounded
                evaluator, and a standard-library model adapter that also runs through the{" "}
                <a href={SWITCHYARD}>Switchyard</a> gateway.
              </p>
              <ul className="eng-list">
                {(meta?.adrs ?? []).map((adr) => (
                  <li key={adr.path}>
                    <a href={code(adr.path)} rel="noopener">
                      {adr.title.replace(/^Architecture Decision /, "ADR ")}
                    </a>
                  </li>
                ))}
                <li>
                  <a href={tree("src/claimbench")} rel="noopener">
                    Browse src/claimbench
                  </a>
                </li>
              </ul>
            </div>
          </article>

          <article className="eng-block">
            <span className="eng-no">002</span>
            <div>
              <h3>Tests and CI</h3>
              <p>
                {meta?.tests ?? "…"} tests across unit, integration and end-to-end suites, all offline with no API key. Every
                one of the {meta?.scenarios ?? "…"} scenarios ships a scripted reference agent, and CI fails if any of them is
                graded wrong. A clean wheel install must reproduce a byte-identical trace from the same seed.
              </p>
              <ul className="eng-list">
                <li>
                  <a href={`${REPO}/actions`} rel="noopener">
                    CI runs on GitHub Actions
                  </a>
                </li>
                <li>
                  <a href={tree("tests")} rel="noopener">
                    tests/
                  </a>
                </li>
              </ul>
            </div>
          </article>

          <article className="eng-block">
            <span className="eng-no">003</span>
            <div>
              <h3>Reproduce every number in one command</h3>
              <p>The published sweep, its exact model IDs and repeat count, and the script that turns it into these tables.</p>
              <div className="eng-code">
                <CodeBlock code={reproduce(sweep, models, repeats)} language="bash" filename="terminal" copyable />
              </div>
              {__BUILD_COMMIT__ !== "unknown" && (
                <p className="small muted">
                  This page was built from commit{" "}
                  <a href={`${REPO}/commit/${__BUILD_COMMIT__}`}>{__BUILD_COMMIT__.slice(0, 7)}</a>.
                </p>
              )}
            </div>
          </article>
        </div>
      </div>
    </section>
  );
}
