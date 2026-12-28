import type { ReactNode } from "react";
import { ArrowUpRight } from "@phosphor-icons/react";

/** A link that leaves the site. `about` names what it is about, when the text alone does not. */
export function Ext({ href, about, children }: { href: string; about?: string; children: string | ReactNode }) {
  return (
    <a className="ext" href={href} rel="noopener" aria-label={about && `${children}: ${about}`}>
      {children}
      <ArrowUpRight size={12} aria-hidden />
    </a>
  );
}
