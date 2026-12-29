import { useEffect, useState } from "react";
import { Check, Copy } from "@phosphor-icons/react";

/** A small file to save, with its name and a copy button. */
export function CodeFile({ name, text }: { name: string; text: string }) {
  const [state, setState] = useState<"idle" | "copied" | "failed">("idle");

  useEffect(() => {
    if (state === "idle") return;
    const timer = window.setTimeout(() => setState("idle"), 1600);
    return () => window.clearTimeout(timer);
  }, [state]);

  const copy = () => {
    setState("copied");
    navigator.clipboard?.writeText(text).catch(() => setState("failed"));
  };

  return (
    <div className="code-file">
      <div className="code-file-head">
        <span>{name}</span>
        <button type="button" onClick={copy} aria-label={`Copy ${name}`}>
          {state === "copied" ? <Check size={14} weight="bold" aria-hidden /> : <Copy size={14} aria-hidden />}
          <span aria-live="polite">{state === "copied" ? "Copied" : state === "failed" ? "Copy failed" : "Copy"}</span>
        </button>
      </div>
      <pre tabIndex={0} aria-label={name}>
        <code>{text.trimEnd()}</code>
      </pre>
    </div>
  );
}
