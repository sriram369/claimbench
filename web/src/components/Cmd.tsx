import { useEffect, useState } from "react";
import { Check, Copy } from "@phosphor-icons/react";

/** A one-line shell command with a copy button. The icon turns to a tick on click.
    `breakAt` shows a long command on two lines, the way a shell writes it. What is copied stays one line.
    `prompt` is for text that goes to a coding agent, not to a shell. */
export function Cmd({ command, breakAt, prompt = false }: { command: string; breakAt?: string; prompt?: boolean }) {
  const [state, setState] = useState<"idle" | "copied" | "failed">("idle");

  useEffect(() => {
    if (state === "idle") return;
    const timer = window.setTimeout(() => setState("idle"), 1600);
    return () => window.clearTimeout(timer);
  }, [state]);

  const copy = () => {
    setState("copied");
    navigator.clipboard?.writeText(command).catch(() => setState("failed"));
  };

  return (
    <div className={prompt ? "cmd is-prompt" : "cmd"}>
      {!prompt && (
        <span className="cmd-dollar" aria-hidden="true">
          $
        </span>
      )}
      <code title={command}>{breakAt ? command.replace(` ${breakAt}`, ` \\\n  ${breakAt}`) : command}</code>
      <button type="button" onClick={copy} aria-label={`Copy ${prompt ? "prompt" : "command"}: ${command}`}>
        {state === "copied" ? <Check size={14} weight="bold" aria-hidden /> : <Copy size={14} aria-hidden />}
        <span aria-live="polite">{state === "copied" ? "Copied" : state === "failed" ? "Copy failed" : "Copy"}</span>
      </button>
    </div>
  );
}
