import type { ReactNode } from "react";

export type Crumb = { label: string; href?: string };

/** Every page but the home page: a large title, one or two sentences, and then the content. */
export function Page({ title, lede, crumbs, children }: { title: string; lede?: ReactNode; crumbs?: Crumb[]; children: ReactNode }) {
  return (
    <div className="wide sheet">
      <header className="opening is-sub">
        {crumbs && (
          <nav className="crumbs" aria-label="Breadcrumb">
            {crumbs.map((c, i) => (
              <span key={c.label}>
                {i > 0 && <span aria-hidden="true"> / </span>}
                {c.href ? <a href={c.href}>{c.label}</a> : <span aria-current="page">{c.label}</span>}
              </span>
            ))}
          </nav>
        )}
        <h1>{title}</h1>
        {lede && <p>{lede}</p>}
      </header>
      {children}
    </div>
  );
}
