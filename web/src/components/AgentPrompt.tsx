import { useState } from "react";
import { Cmd } from "@/components/Cmd";
import { SegmentedControl } from "@/components/ui/segmented-control";
import { SITE } from "@/lib/site";

type Agent = "claude" | "cursor" | "codex";

/* The wording differs only where the agents differ: Codex runs sandboxed without network by
   default, and Cursor's agent works in the open workspace. */
const PROMPTS: Record<Agent, string> = {
  claude: `Read ${SITE}/agents.md and follow it to set up ClaimBench here and run my first evaluation.`,
  cursor: `Read ${SITE}/agents.md and follow it in this workspace's terminal to set up ClaimBench and run my first evaluation.`,
  codex: `Read ${SITE}/agents.md and follow it to set up ClaimBench and run my first evaluation. You need network access for git clone and pip.`,
};

/** A copyable one-line prompt for a coding agent, pointing at the site's agents.md. */
export function AgentPrompt() {
  const [agent, setAgent] = useState<Agent>("claude");
  return (
    <div className="try" role="group" aria-label="Prompt for your coding agent">
      <SegmentedControl<Agent>
        size="sm"
        kind="tabs"
        aria-label="Coding agent"
        value={agent}
        onChange={setAgent}
        options={[
          { value: "claude", label: "Claude Code" },
          { value: "cursor", label: "Cursor" },
          { value: "codex", label: "Codex" },
        ]}
      />
      <Cmd prompt command={PROMPTS[agent]} />
      <p className="try-note">
        It runs the free demo, then tests one real model on one task with your own OpenRouter key. This takes a few minutes.{" "}
        <a href="/agents.md">Read agents.md</a>
      </p>
    </div>
  );
}
