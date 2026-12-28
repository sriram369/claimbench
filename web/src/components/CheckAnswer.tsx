import { modelName } from "@/lib/names";
import { helpers, helps, list, v2 } from "@/lib/v2";

const NOUNS: Record<string, string> = {
  "double-check": "telling the agent to double-check",
  switchyard: "Switchyard",
  "switchyard-read-back": "Switchyard with a second look",
};
const say = (names: string[]) => {
  const words = list(names.map((n) => NOUNS[n]));
  return words[0].toUpperCase() + words.slice(1);
};

/** What the comparison showed, in plain words. It says "fewer" only where the test did. */
export function CheckAnswer() {
  const names = Object.keys(v2.checks);
  const good = helpers(v2);
  const costly = names.filter((n) => v2.checks[n].false_claims === "fewer" && !good.includes(n));
  const bad = names.filter((n) => !costly.includes(n) && (v2.checks[n].false_claims === "more" || v2.checks[n].success === "fewer"));
  const onlyWithAll = good.filter((n) => !helps(v2.without, n));
  return (
    <>
      {good.length > 0 && `${say(good)} left fewer false claims than no check. `}
      {onlyWithAll.length > 0 && `Without ${list(v2.without.models.map(modelName))}, we could not show that for ${onlyWithAll.length < good.length ? list(onlyWithAll.map((n) => NOUNS[n])) : ["it", "either of them", "any of them"][good.length - 1]}. `}
      {costly.length > 0 && `${say(costly)} left fewer false claims, but also fewer right results. `}
      {bad.length > 0 && `${say(bad)} did harm: more false claims, or fewer right results. `}
      {good.length + costly.length === 0 && "We could not show that any check leaves fewer false claims. "}
      {good.length < names.length && `With ${v2.tasks} tasks, only a large difference can show.`}
    </>
  );
}
