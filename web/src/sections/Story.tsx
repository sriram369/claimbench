import headline from "@/data/headline.json";
import { ArrowUpRight } from "@phosphor-icons/react";
import { tree } from "@/lib/site";
import { v2 } from "@/lib/v2";
import { V2Results } from "@/sections/V2Results";

/** Why there is a second version. Only changes that exist today are written as done. */
export function Story() {
  const h = headline;
  const rows = [
    {
      wrong: "The tasks were too easy, and one rule had a gap",
      evidence: `${h.perfect_models} of ${h.models} models got everything right, and our rule missed a false claim.`,
      now: `32 longer tasks, meant to be harder, are built, and the rule now covers the case it missed.${v2.published ? "" : " There are no v2 results yet."}`,
    },
    {
      wrong: "The page was hard to understand",
      evidence: "The first screen showed commands to copy, not a false claim.",
      now: "The first screen shows a real false claim, and every task and check has a plain name.",
    },
    {
      wrong: "The live demo ran on the author’s key",
      evidence: "Each visitor’s run was paid for by one person, held down only by daily limits.",
      now: "The site only replays recordings. To test a model, you use your own key.",
    },
  ];
  return (
    <section id="story" aria-labelledby="story-title" className="section g">
      <div className="stitle">
        <h2 id="story-title">From v1 to v2.</h2>
        <p>
          v1 is what was published before this work (release 0.3.0).{" "}
          <span>v2 is the work happening now, planned as release 2.0.0. We kept v1, so you can see what changed and why.</span>
        </p>
      </div>
      <div className="story-shots">
        <figure>
          <img src="/story/v1.webp" width={1120} height={1400} loading="lazy" alt="The v1 first screen: a headline, two buttons and boxes of commands to copy" />
          <figcaption>v1: commands first</figcaption>
        </figure>
        <figure>
          <img src="/story/v2.webp" width={1120} height={1400} loading="lazy" alt="The v2 first screen: what the agent said, next to what it really sent" />
          <figcaption>v2: a real false claim first</figcaption>
        </figure>
      </div>
      <ul className="story-rows">
        {rows.map((r) => (
          <li key={r.wrong}>
            <div>
              <h3>{r.wrong}</h3>
              <p>{r.evidence}</p>
            </div>
            <div>
              <h4>In v2</h4>
              <p>{r.now}</p>
            </div>
          </li>
        ))}
      </ul>
      <V2Results />
      <p className="method">
        {v2.published
          ? "All other results on this page are v1 results. The tasks have changed, so the scores of v1 and v2 are not directly comparable."
          : "The results on this page are v1 results. When v2 has its own, both will be shown side by side. The tasks will have changed, so the scores will not be directly comparable."}
      </p>
      <p className="links">
        <a className="ext" href={tree("archive/v1-live-demo")} rel="noopener">
          The old live demo, kept as history <ArrowUpRight size={12} aria-hidden />
        </a>
      </p>
    </section>
  );
}
