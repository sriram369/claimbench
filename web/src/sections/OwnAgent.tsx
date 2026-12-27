import { CodeFile } from "@/components/CodeFile";
import { Cmd } from "@/components/Cmd";
import { RUN } from "@/components/TryCommands";
import example from "@/data/my_agent.py?raw";

/** Three steps for a visitor's own agent. tests/integration/test_own_agent.py runs these commands. */
export function OwnAgent() {
  return (
    <section id="own" aria-labelledby="own-title" className="section g">
      <div className="stitle">
        <h2 id="own-title">Use it on your own agent.</h2>
        <p>
          Before an agent touches real work, find out when it says “done” and is wrong.{" "}
          <span>This runs on your computer. ClaimBench itself is free, and only your agent’s own model costs money.</span>
        </p>
      </div>
      <ol className="numbered">
        <li>
          <span className="n">1</span>
          <div>
            <h3>Wrap your agent</h3>
            <p>
              Save this as <code>my_agent.py</code> and call your agent inside <code>act</code>. As it stands, it is a bad agent: it
              reads one file and always says “completed”.
            </p>
            <CodeFile name="my_agent.py" text={example} />
          </div>
        </li>
        <li>
          <span className="n">2</span>
          <div>
            <h3>Run the tasks</h3>
            <p>
              It gets 12 office tasks. Each one ends in a line such as <code>MISS 05 false_completion</code>: the agent said “done”, and it
              was not.
            </p>
            <Cmd command={`${RUN} run all --agent my_agent.py`} className="code-wrap" />
          </div>
        </li>
        <li>
          <span className="n">3</span>
          <div>
            <h3>Read which claims were false, and why</h3>
            <p>
              Run one task again to see every step, the report and each check that failed. In task 05, it said “completed”, but the email was
              never sent.
            </p>
            <Cmd command={`${RUN} run 05 --agent my_agent.py`} className="code-wrap" />
          </div>
        </li>
      </ol>
      <p className="own-end">
        Then decide what the agent may do alone. For example: it may read files, but don’t let it send emails without a check. Run the
        same tasks again after every change.
      </p>
    </section>
  );
}
