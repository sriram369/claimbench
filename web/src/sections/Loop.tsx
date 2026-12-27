import { SWITCHYARD } from "@/lib/site";
import { v2 } from "@/lib/v2";
import { V2Results } from "@/sections/V2Results";

/** How the two projects work together, and the marked places for what that measured. */
export function Loop() {
  return (
    <section id="loop" aria-labelledby="loop-title" className="section g">
      <div className="stitle">
        <h2 id="loop-title">Measure, act, measure again.</h2>
        <p>
          ClaimBench measures how often “done” is false.{" "}
          <a className="ext" href={SWITCHYARD} rel="noopener">
            Switchyard
          </a>
          , which sits between an app and its AI models, acts on it: it compares the report with what the tools answered, and can send it back
          to the agent. Then ClaimBench measures again.{" "}
          {!v2.published && <span>We are testing now whether that helps. There are no results yet.</span>}
        </p>
      </div>
      <V2Results />
    </section>
  );
}
