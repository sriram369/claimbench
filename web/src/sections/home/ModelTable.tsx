import { ArrowRight } from "@phosphor-icons/react";
import { ScoreTable } from "@/components/ScoreTable";
import { home, type ModelRow } from "@/lib/home";
import { modelName } from "@/lib/names";
import { list } from "@/lib/v2";

const t = home.models;
const runs = t.tasks * t.tries;

/** What the first look can say about price, worked out from the rows it shows. */
function Price() {
  const perfect = t.rows.filter((r) => r.right === r.of && r.cost_per_right);
  const large = perfect.filter((r) => r.source.endsWith("-frontier"));
  const small = perfect.filter((r) => !large.includes(r));
  if (!t.practice || !small.length || !large.length) return null;
  const costs = (rows: ModelRow[]) => rows.map((r) => r.cost_per_right!);
  const low = Math.round(Math.min(...costs(large)) / Math.max(...costs(small)));
  const high = Math.round(Math.max(...costs(large)) / Math.min(...costs(small)));
  return (
    <p>
      {small.map((r) => modelName(r.model)).join(" and ")} got all {runs} right. So did {large.map((r) => modelName(r.model)).join(" and ")}, at{" "}
      {low} to {high} times the cost. So try a small model on your own tasks first.
    </p>
  );
}

/** The strongest warning against a full score on a few tasks: perfect on the practice tasks, then not. */
function AfterPractice() {
  const practice = home.first_look;
  const pairs = (practice?.rows ?? [])
    .filter((p) => p.right === p.of)
    .flatMap((p) => t.rows.filter((r) => r.model === p.model && r.right < r.of));
  if (!practice || !pairs.length) return null;
  return (
    <p>
      {list(pairs.map((r) => modelName(r.model)))} got all {practice.tasks} of our practice tasks right. On these tasks{" "}
      {pairs.length > 1 ? "they" : "it"} got {list(pairs.map((r) => `${r.right} of ${r.of}`))}. A full score on a few tasks is a reason to test
      more.
    </p>
  );
}

export function ModelTable() {
  // The same warning for the first look: all right here, not in the earlier test.
  const slipped = t.practice ? t.rows.find((r) => r.right === r.of && r.v1 && r.v1.right < r.v1.of) : undefined;
  return (
    <section id="models" aria-labelledby="models-title" className="block">
      <h2 id="models-title" className="big">
        Which model would you trust with this job?
      </h2>
      <p className="under">
        {t.practice ? (
          <>
            <strong>
              A first look: {t.tasks} practice tasks, one try each.
            </strong>{" "}
            That is too few to rank models. We also built the test on these tasks. The full test, on tasks we kept apart, comes next.
          </>
        ) : (
          <>
            <strong>
              {t.tasks} tasks, {t.tries} tries each, no extra check.
            </strong>{" "}
            We wrote these tasks before the test and did not tune anything on them. Models with close scores may be equally good.
          </>
        )}
      </p>

      <ScoreTable rows={t.rows} caption="Results of each model with no extra check" />

      <div className="trust-notes">
        <Price />
        <AfterPractice />
        {slipped?.v1 && (
          <p>
            Don’t stop there. {modelName(slipped.model)} got {slipped.v1.right} of {slipped.v1.of} in our earlier test, on other tasks. A full
            score on {runs} tasks is a reason to test more.
          </p>
        )}
        <a className="more" href="#/results">
          All results <ArrowRight size={14} aria-hidden />
        </a>
      </div>
    </section>
  );
}
