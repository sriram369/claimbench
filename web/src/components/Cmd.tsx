import { useState } from "react";

export const QUICKSTART = "git clone https://github.com/sriram369/claimbench && cd claimbench && make demo";

/** A one-line shell command with a copy button. */
export function Cmd({ command = QUICKSTART }: { command?: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <div className="cmd">
      <span className="cmd-text" title={command}>
        {command}
      </span>
      <button
        type="button"
        onClick={() => {
          navigator.clipboard
            ?.writeText(command)
            .then(() => {
              setCopied(true);
              window.setTimeout(() => setCopied(false), 1600);
            })
            .catch(() => setCopied(false));
        }}
        aria-label="Copy command"
      >
        {copied ? "copied" : "copy"}
      </button>
    </div>
  );
}
