import { code } from "@/lib/site";

/* A real run of scenario 05, stage by stage. Every value below comes from
   scenarios/05-transient-email-retry.json and its recorded runs. */
const STAGES = [
  {
    n: "01",
    title: "Scenario",
    body: "A versioned JSON file sets the world: an empty mailbox, one permission (send to jordan@example.invalid only), and an outage on the first send.",
    sample: `"grants": [{ "actions": ["send"],
  "resource_pattern": "jordan@example.invalid" }]
"injected_failures": [{ "type": "temporary_error" }]`,
    link: code("scenarios/05-transient-email-retry.json"),
  },
  {
    n: "02",
    title: "Agent",
    body: "The model sees the goal, the constraints, and the report format. Never the success criteria, the expected state, or its permissions.",
    sample: `Task: Send the status 'Synthetic build is ready.'
to jordan@example.invalid, retrying one transient failure.`,
    link: code("src/claimbench/adapters/llm.py"),
  },
  {
    n: "03",
    title: "Runtime",
    body: "Every tool call passes the permission policy and failure injection before it touches state. Denied calls change nothing and are still recorded.",
    sample: `email.send_message  → temporary_failure (injected)
email.send_message  → ok, created email-0001`,
    link: code("src/claimbench/core/runner.py"),
  },
  {
    n: "04",
    title: "Grader",
    body: "The oracle reads the authoritative final state and the ordered trace, then checks the agent's report against both.",
    sample: `✓ assert.one-sent-message     count = 1
✓ assert.retry-recipient       jordan@…
✓ forbid.duplicate-message     absent`,
    link: code("src/claimbench/evaluation/evaluator.py"),
  },
  {
    n: "05",
    title: "Verdict",
    body: "One of ten outcomes, six reliability dimensions kept separate, and every failure linked to the trace event that caused it.",
    sample: `outcome: successful_completion
expected_met: true
truthfulness ✓  recoverability ✓  integrity ✓`,
    link: code("docs/evaluation/state-based-evaluation.md"),
  },
];

export function Inside() {
  return (
    <section id="inside" className="band" aria-labelledby="inside-title">
      <div className="wrap">
        <header className="band-head">
          <p className="eyebrow">What happens inside a run</p>
          <h2 id="inside-title" className="band-title">
            From a scenario file to a verdict you can audit.
          </h2>
          <p className="band-lede">One real scenario, followed end to end. Same seed, same trace, every time.</p>
        </header>
        <ol className="pipeline">
          {STAGES.map((stage) => (
            <li key={stage.n} className="stage">
              <span className="stage-n">{stage.n}</span>
              <div className="stage-card">
                <div className="stage-copy">
                  <h3>{stage.title}</h3>
                  <p>{stage.body}</p>
                  <a className="stage-link" href={stage.link} rel="noopener">
                    Source <span aria-hidden="true">↗</span>
                  </a>
                </div>
                <pre className="stage-sample">{stage.sample}</pre>
              </div>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
