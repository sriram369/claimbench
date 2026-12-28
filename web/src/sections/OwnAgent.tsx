import { CodeFile } from "@/components/CodeFile";
import { Cmd } from "@/components/Cmd";
import { RUN } from "@/components/TryCommands";
import example from "@/data/my_agent.py?raw";

/** Three steps for a visitor's own agent. tests/integration/test_own_agent.py runs these commands. */
export function OwnAgent() {
  return (
    <section id="own" aria-label="Three steps" className="first">
      <ol className="pairs is-guide">
        <li>
          <div>
            <h2>Wrap your agent</h2>
            <p>
              Save this as <code>my_agent.py</code> and call your agent inside <code>act</code>. As it stands, it is a bad agent: it reads one
              file and always says “completed”.
            </p>
          </div>
          <CodeFile name="my_agent.py" text={example} />
        </li>
        <li>
          <div>
            <h2>Run the tasks</h2>
            <p>
              It gets 12 office tasks. A line such as <code>MISS 05 false_completion</code> means that the agent said “done”, and it was not.
            </p>
          </div>
          <Cmd command={`${RUN} run all --agent my_agent.py`} breakAt="claimbench run" />
        </li>
        <li>
          <div>
            <h2>See why a claim was false</h2>
            <p>
              Run one task again to see every step, the report and each check that failed. In task 05, the sample agent said “completed”, but the
              email was never sent.
            </p>
          </div>
          <Cmd command={`${RUN} run 05 --agent my_agent.py`} breakAt="claimbench run" />
        </li>
      </ol>
      <p className="under">
        <strong>Then decide what the agent may do alone.</strong> For example: it may read files, but someone looks before it sends an email.
        Run the same tasks again after every change.
      </p>
    </section>
  );
}
