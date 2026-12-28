import { Ext } from "@/components/Ext";
import { home } from "@/lib/home";
import { modelName } from "@/lib/names";
import { SWITCHYARD, code } from "@/lib/site";
import { v2 } from "@/lib/v2";
import { V2Results } from "@/sections/V2Results";

const { source, tasks, rows } = home.second_try;

/** The practice tasks ran twice. The home page keeps the first time, so the second is told here,
    with the check that we tried in both. */
export function SecondTry() {
  const changed = rows.filter((r) => r.right !== r.first_right);
  const falser = rows.filter((r) => r.right === r.first_right && r.false_claims > r.first_false_claims);
  return (
    <section id="loop" aria-labelledby="loop-title" className="block">
      <h2 id="loop-title" className="big">
        We ran the {tasks} practice tasks twice
      </h2>
      <p className="under">
        The home page shows the first time. Then we fixed our tools and ran them again.{" "}
        {changed.map((r, i) => (
          <span key={r.model}>
            {i > 0 && (i === changed.length - 1 ? " and " : ", ")}
            {modelName(r.model)} got <strong>{r.right}</strong> right (before: {r.first_right})
          </span>
        ))}
        . The other {rows.length - changed.length} got as many right as before
        {falser.map((r) => `, but ${modelName(r.model)} made ${r.false_claims} false claims and not ${r.first_false_claims}`)}.{" "}
        <Ext href={code(`${source}/reading.md`)}>How we read that run</Ext>
      </p>
      <p className="under">
        Both times we also tried a check. <Ext href={SWITCHYARD}>Switchyard</Ext> sits between an app and its AI models. It compares the
        agent’s report with what the tools answered, and can send the report back.{" "}
        {!v2.published && (
          <strong>These two runs do not show that it helps, and {tasks} tasks are too few to prove anything.</strong>
        )}
      </p>
      <V2Results />
    </section>
  );
}
