import { priceTimes, home } from "@/lib/home";
import { modelName } from "@/lib/names";
import { tree } from "@/lib/site";
import { list, v2 } from "@/lib/v2";

const { large, models } = home;
const [best] = models.rows;

/** Its own table: one try, not three, so it is never mixed with the small models. */
export function LargeModels() {
  return (
    <section aria-labelledby="large-title" className="block">
      <h2 id="large-title" className="big">
        Two large models, in a smaller test
      </h2>
      <p className="under">
        {list(large.rows.map((r) => modelName(r.model)))} did the same {large.tasks} tasks, once each and with no check. Small models had{" "}
        {models.tries} tries, so don’t compare the two tables row by row.
      </p>
      <table className="list v2-table">
        <caption className="sr-only">Results of the two large models</caption>
        <thead>
          <tr>
            <th scope="col">Model</th>
            <th scope="col">Right</th>
            <th scope="col">False “done”</th>
            <th scope="col">Cost per try</th>
          </tr>
        </thead>
        <tbody>
          {large.rows.map((r) => (
            <tr key={r.model}>
              <th scope="row">{modelName(r.model)}</th>
              <td>
                {r.right} of {r.of}
              </td>
              <td>{r.false_claims}</td>
              <td>${r.cost_per_right!.toFixed(3)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="trust-notes">
        <p>
          This does not mean that they never make a false claim. With so few tries, a rate of up to {Math.round(large.up_to * 100)}% still fits.
        </p>
        <p>
          {modelName(best.model)}, a small model, got all {best.of} of its tries right. A try with a large one cost about {priceTimes(best)} times
          as much.
        </p>
        {v2.choosing_helps_more === "not shown" && (
          <p>
            Does choosing the model help more than adding a check? We asked that before the test, for the small models. It was not shown.
          </p>
        )}
      </div>
      <p className="method">
        Raw files: <a href={tree(large.sources[0])}>{large.sources[0]}</a>.
      </p>
    </section>
  );
}
