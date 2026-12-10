import { useEffect, useState } from "react";
import { Check, Copy } from "@phosphor-icons/react";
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
  const [copied, setCopied] = useState(false);
  const prompt = PROMPTS[agent];

  useEffect(() => {
    if (!copied) return;
    const timer = window.setTimeout(() => setCopied(false), 1600);
    return () => window.clearTimeout(timer);
  }, [copied]);

  return (
    <div className="agent-box" role="group" aria-label="Prompt for your coding agent">
      <div className="agent-head">
        <span>For your agent</span>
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
      </div>
      <div className="agent-prompt">
        <p>{prompt}</p>
        <button
          type="button"
          onClick={() => {
            setCopied(true);
            navigator.clipboard?.writeText(prompt).catch(() => setCopied(false));
          }}
          aria-label="Copy prompt"
        >
          {copied ? <Check size={14} weight="bold" aria-hidden /> : <Copy size={14} aria-hidden />}
          <span aria-live="polite">{copied ? "Copied" : "Copy"}</span>
        </button>
      </div>
      <p className="agent-foot">
        Your agent runs the offline demo with uvx, no clone needed, then grades one live model on one scenario with your own
        OpenRouter key, in a few minutes. <a href="/agents.md">Read agents.md</a>
      </p>
    </div>
  );
}
