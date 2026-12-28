import { Ext } from "@/components/Ext";
import { ScoreTable } from "@/components/ScoreTable";
import { home } from "@/lib/home";
import { modelName } from "@/lib/names";
import { SWITCHYARD, code } from "@/lib/site";

const { source, tasks, rows } = home.second_try;
const first = home.first_look;

/** The practice tasks ran twice. The first time is on the home page until the held-out run takes
    its place there, and then it is shown here. The check that we tried in both is told here too. */
export function SecondTry() {
  const changed = rows.filter((r) => r.right !== r.first_right);
  const falser = rows.filter((r) => r.right === r.first_right && r.false_claims > r.first_false_claims);
  return (
    <section id="loop" aria-labelledby="loop-title" className="block">
      <h2 id="loop-title" className="big">
        {first ? "Before that, we" : "We"} ran {tasks} practice tasks twice
      </h2>
      {first && (
        <>
          <p className="under">We built the test on these tasks. This is the first time, with one try each and no check.</p>
          <ScoreTable rows={first.rows} caption="Results of each model on the practice tasks, the first time" />
        </>
      )}
      <p className="under">
        {first ? "Then we fixed our tools and ran the small models again. " : "The home page shows the first time. Then we fixed our tools and ran them again. "}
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
        <strong>These two runs do not show that it helps, and {tasks} tasks are too few to prove anything.</strong>
      </p>
    </section>
  );
}
