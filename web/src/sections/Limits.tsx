import headline from "@/data/headline.json";

export function Limits() {
  const h = headline;
  const date = new Date(`${h.sweep}T00:00:00Z`).toLocaleDateString("en-US", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
  return (
    <section id="limits" aria-labelledby="limits-title" className="section g">
      <div className="stitle">
        <h2 id="limits-title">What this doesn’t tell you.</h2>
      </div>
      <ul className="limits">
        <li>
          <strong>How your agent does on your work.</strong> These tasks are made up: email, files and a calendar in a small office.
        </li>
        <li>
          <strong>How a model does today.</strong> We tested {h.models} models on one date, {date}. A provider can change a model at any
          time.
        </li>
        <li>
          <strong>That a model with no false claims is safe.</strong> {h.scenarios} tasks are few, and {h.perfect_models} of {h.models}{" "}
          models got every one right.
        </li>
      </ul>
    </section>
  );
}
