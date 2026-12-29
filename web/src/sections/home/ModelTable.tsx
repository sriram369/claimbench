import { ArrowRight } from "@phosphor-icons/react";
import { ScoreTable } from "@/components/ScoreTable";
import { home, priceTimes } from "@/lib/home";
import { modelName } from "@/lib/names";
import { list, v2 } from "@/lib/v2";

const { models: t, large, first_look: practice } = home;
const names = (rows: { model: string }[]) => list(rows.map((r) => modelName(r.model)));

/** The large models had one try, not three, so they get a sentence here and their own table on the results page. */
function Large() {
  const small = t.rows.filter((r) => r.right === r.of);
  return (
    <p>
      {names(small)} got all {t.tasks * t.tries} right. Two large models, {names(large.rows)}, had one try at each task and got{" "}
      {large.rows[0].right} of {large.rows[0].of} each. A try with them cost about {priceTimes(small[0])} times as much.
    </p>
  );
}

/** The strongest warning against a full score on a few tasks: perfect on the practice tasks, then not. */
function AfterPractice() {
  const pairs = practice.rows
    .filter((p) => p.right === p.of)
    .flatMap((p) => t.rows.filter((r) => r.model === p.model && r.right < r.of));
  return (
    <p>
      A full score is a reason to test more, not to stop. {names(pairs)} got all {practice.tasks} of our practice tasks right. On these tasks
      they got {list(pairs.map((r) => `${r.right} of ${r.of}`))}.
    </p>
  );
}

export function ModelTable() {
  return (
    <section id="models" aria-labelledby="models-title" className="block">
      <h2 id="models-title" className="big">
        Which model would you trust with this job?
      </h2>
      <p className="under">
        <strong>
          The same {t.tasks} tasks, {t.tries} tries each, no extra check.
        </strong>{" "}
        We wrote these tasks before the test and did not tune anything on them. Models with close scores may be equally good.
      </p>

      <ScoreTable rows={t.rows} caption="Results of each model with no extra check" />

      <div className="trust-notes">
        <Large />
        <AfterPractice />
        {v2.choosing_helps_more === "not shown" && (
          <p>We also asked if choosing the model helps more than adding a check. Our test did not show that.</p>
        )}
        <a className="more" href="#/results">
          All results <ArrowRight size={14} aria-hidden />
        </a>
      </div>
    </section>
  );
}
