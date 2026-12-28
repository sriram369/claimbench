import { ArrowUpRight } from "@phosphor-icons/react";
import { home } from "@/lib/home";
import { modelName } from "@/lib/names";
import { code } from "@/lib/site";

const { source, tasks, rows } = home.second_try;

/** The practice tasks ran twice. The home page keeps the first time, so the second is told here. */
export function SecondTry() {
  const changed = rows.filter((r) => r.right !== r.first_right);
  const falser = rows.filter((r) => r.right === r.first_right && r.false_claims > r.first_false_claims);
  return (
    <p className="under">
      After we fixed our tools, we ran the {tasks} practice tasks from the home page again.{" "}
      {changed.map((r, i) => (
        <span key={r.model}>
          {i > 0 && (i === changed.length - 1 ? " and " : ", ")}
          {modelName(r.model)} got {r.right} right (before: {r.first_right})
        </span>
      ))}
      . The other {rows.length - changed.length} got as many right as before
      {falser.map((r) => `, but ${modelName(r.model)} made ${r.false_claims} false claims and not ${r.first_false_claims}`)}.{" "}
      <a className="ext" href={code(`${source}/reading.md`)} rel="noopener">
        How we read that run <ArrowUpRight size={12} aria-hidden />
      </a>
    </p>
  );
}
