import { Cmd } from "@/components/Cmd";
import { Ext } from "@/components/Ext";
import type { Meta } from "@/lib/meta";
import { code, REPO, tree } from "@/lib/site";

/** For engineers. The numbers come from the repository (build_meta in scripts/build_site_data.py). */
export function Engineering({ meta, sweep }: { meta: Meta | null; sweep: string }) {
  return (
    <section id="engineering" aria-labelledby="engineering-title" className="block">
      <h2 id="engineering-title" className="big">
        Built to be checked
      </h2>
      <p className="under">For engineers. The design, the tests and the results are all in the repository.</p>
      <ul className="pairs">
        <li>
          <h3>Design records</h3>
          <div>
            <p>
              A portable scenario schema (v{meta?.schema_version ?? "…"}), a deterministic runtime with permissions per resource and failures
              added on purpose, synthetic email, file and calendar environments, and an evaluator that reads their final state.
            </p>
            <p className="links">
              {(meta?.adrs ?? []).map((adr) => (
                <Ext key={adr.path} href={code(adr.path)} about={adr.title.replace(/^.*?:\s*/, "")}>
                  {`ADR ${Number(adr.title.match(/\d+/)?.[0])}`}
                </Ext>
              ))}
              <Ext href={tree("src/claimbench")}>src/claimbench</Ext>
            </p>
          </div>
        </li>
        <li>
          <h3>{meta?.tests ?? "…"} tests, all offline</h3>
          <div>
            <p>
              Unit, integration and end-to-end, with mypy --strict and at least 85% branch coverage. Every one of the {meta?.scenarios ?? "…"} v1
              tasks has a scripted agent that the grader must judge correctly. A clean install must replay the same trace, byte for byte.
            </p>
            <p className="links">
              <Ext href={tree("tests")}>tests/</Ext>
              <Ext href={code(".github/workflows/ci.yml")}>CI workflow</Ext>
              <Ext href={`${REPO}/actions`}>CI runs</Ext>
            </p>
          </div>
        </li>
        <li>
          <h3>One command runs the first full test again</h3>
          <div>
            <p>It uses the same models and the same number of tries. You need an OpenRouter key, and it costs about a dollar.</p>
            <Cmd command={`make reproduce SWEEP=${sweep}`} />
            {__BUILD_COMMIT__ !== "unknown" && (
              <p>
                This page was built from commit <Ext href={`${REPO}/commit/${__BUILD_COMMIT__}`}>{__BUILD_COMMIT__.slice(0, 7)}</Ext>
              </p>
            )}
          </div>
        </li>
      </ul>
    </section>
  );
}
