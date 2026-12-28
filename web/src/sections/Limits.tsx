import headline from "@/data/headline.json";
import { longDate } from "@/lib/names";

const h = headline;

export function Limits() {
  return (
    <section id="limits" aria-labelledby="limits-title" className="block">
      <h2 id="limits-title" className="big">
        What this doesn’t tell you
      </h2>
      <ul className="pairs">
        <li>
          <h3>How your agent does on your work</h3>
          <p>These tasks are made up: email, files and a calendar in a small office.</p>
        </li>
        <li>
          <h3>How a model does today</h3>
          <p>
            We tested {h.models} models on one date, {longDate(h.sweep)}. A provider can change a model at any time.
          </p>
        </li>
        <li>
          <h3>That a model with no false claims is safe</h3>
          <p>
            {h.scenarios} tasks are few, and {h.perfect_models} of {h.models} models got every one right.
          </p>
        </li>
      </ul>
    </section>
  );
}
