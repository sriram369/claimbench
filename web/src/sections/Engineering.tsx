import { useEffect, useState, type ReactNode } from "react";
import { ArrowUpRight } from "@phosphor-icons/react";
import { Cmd } from "@/components/Cmd";
import { load } from "@/lib/data";
import { code, REPO, tree } from "@/lib/site";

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

function Ext({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a className="ext" href={href} rel="noopener">
      {children}
      <ArrowUpRight size={12} aria-hidden />
    </a>
  );
}

function Numbered({ n, title, text, children }: { n: string; title: string; text: ReactNode; children?: ReactNode }) {
  return (
    <li>
      <span className="n">{n}</span>
      <div>
        <h3>{title}</h3>
        <p>{text}</p>
        {children}
      </div>
    </li>
  );
}

export function Engineering({ meta, sweep }: { meta: Meta | null; sweep: string }) {
  return (
    <section id="engineering" aria-labelledby="engineering-title" className="section g">
      <div className="stitle">
        <h2 id="engineering-title">Built to be checked.</h2>
        <p>The design, the tests and the results are in the repository, and so is everything this page claims.</p>
      </div>
      <ol className="numbered">
        <Numbered
          n="001"
          title="Design records and architecture"
          text={`A portable scenario schema (v${meta?.schema_version ?? "…"}), a deterministic runtime with resource-scoped permissions and failure injection, synthetic email, file and calendar environments, a state-grounded evaluator, and a standard-library model adapter.`}
        >
          <p className="links">
            {(meta?.adrs ?? []).map((adr) => (
              <Ext key={adr.path} href={code(adr.path)}>
                {adr.title.replace(/^Architecture Decision 0*/, "ADR ").replace(/:.*/, "")}
              </Ext>
            ))}
            <Ext href={tree("src/claimbench")}>src/claimbench</Ext>
          </p>
        </Numbered>
        <Numbered
          n="002"
          title="Tests and CI"
          text={`${meta?.tests ?? "…"} offline tests across unit, integration and end-to-end suites, under mypy --strict and an 85% branch-coverage gate. Every one of the ${meta?.scenarios ?? "…"} scenarios ships a scripted reference agent that CI must grade correctly, and a clean wheel install must replay a byte-identical trace.`}
        >
          <p className="links">
            <Ext href={tree("tests")}>tests/</Ext>
            <Ext href={code(".github/workflows/ci.yml")}>CI workflow</Ext>
            <Ext href={`${REPO}/actions`}>CI runs</Ext>
          </p>
        </Numbered>
        <Numbered
          n="003"
          title="Reproduce every number in one command"
          text="The published sweep pins its models and repeat count in its manifest; this re-runs it and prints the same table this page is built from. It needs an OpenRouter key and costs about a dollar."
        >
          <Cmd command={`make reproduce SWEEP=${sweep}`} className="code-wrap" />
          {__BUILD_COMMIT__ !== "unknown" && (
            <p className="small muted" style={{ marginTop: 12 }}>
              This page was built from commit{" "}
              <a className="ext" href={`${REPO}/commit/${__BUILD_COMMIT__}`} style={{ fontSize: 12.5 }}>
                {__BUILD_COMMIT__.slice(0, 7)}
              </a>
              .
            </p>
          )}
        </Numbered>
      </ol>
    </section>
  );
}
