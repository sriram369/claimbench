import { useState } from "react";
import { Cmd } from "@/components/Cmd";
import { SegmentedControl } from "@/components/ui/segmented-control";

/** How the CLI is invoked. Becomes "uvx claimbench" once the package is on PyPI. */
export const RUN = "uvx --from git+https://github.com/sriram369/claimbench claimbench";

type Tab = "try" | "agent" | "contribute";

const TABS: Record<Tab, { label: string; command: string; note: string }> = {
  try: {
    label: "Try it",
    command: `${RUN} demo`,
    note: "Grades three scripted agents in a few seconds on first run. No key, no install, nothing written to disk.",
  },
  agent: {
    label: "Test your agent",
    command: `${RUN} run all --agent my_agent.py`,
    note: "Any class with an act(request, tools) method. For a model instead: run 05 --model <openrouter-id> with your OPENROUTER_API_KEY.",
  },
  contribute: {
    label: "Contributors",
    command: "git clone https://github.com/sriram369/claimbench && cd claimbench && make setup",
    note: "Then make check for lint, types and tests, or make reproduce to re-run the published sweep.",
  },
};

/** The hero's copyable commands, one per way in. */
export function TryCommands() {
  const [tab, setTab] = useState<Tab>("try");
  const current = TABS[tab];
  return (
    <div className="try" role="group" aria-label="Run ClaimBench">
      <SegmentedControl<Tab>
        size="sm"
        kind="tabs"
        aria-label="How to run ClaimBench"
        value={tab}
        onChange={setTab}
        options={(Object.keys(TABS) as Tab[]).map((key) => ({ value: key, label: TABS[key].label }))}
      />
      <Cmd command={current.command} />
      <p className="try-note">{current.note}</p>
    </div>
  );
}
