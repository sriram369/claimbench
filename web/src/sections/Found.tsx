import headline from "@/data/headline.json";
import { SecondTry } from "@/sections/SecondTry";

/** What the first full test (v1) found, in three numbers. */
export function Found() {
  const h = headline;
  return (
    <section id="found" aria-labelledby="found-title" className="section g">
      <h2 id="found-title" className="found-title">
        What our first full test (v1) found
      </h2>
      <ul className="found">
        <li className="is-key">
          <strong>{h.false_claims} false claims caught</strong>
          <span>
            Said “done”, but the work was wrong. All {h.false_claims} by Llama 3.1 8B. Our rule missed at least{" "}
            {h.missed_false_claims.length} more, by another model.
          </span>
        </li>
        <li>
          <strong>
            {h.correct_runs} of {h.scored_runs}
          </strong>
          <span>
            tries were done right. {h.models} AI models, {h.scenarios} tasks, {h.repeats} tries each. {h.provider_errors} of
            those hit a provider error and were not counted.
          </span>
        </li>
        <li>
          <strong>
            {h.perfect_models} of {h.models}
          </strong>
          <span>models got everything right. These first tasks are too easy; harder ones come next.</span>
        </li>
      </ul>
      <SecondTry />
    </section>
  );
}
