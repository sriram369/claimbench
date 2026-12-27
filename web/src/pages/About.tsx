import { Engineering } from "@/sections/Engineering";
import { Story } from "@/sections/Story";
import { Writing } from "@/sections/Writing";
import type { Meta } from "@/lib/meta";

/** The deeper page: how ClaimBench is built, how it changed, and the longer notes. */
export function AboutPage({ meta, sweep }: { meta: Meta | null; sweep: string }) {
  return (
    <>
      <div className="page about-head g">
        <nav className="crumbs" aria-label="Breadcrumb">
          <a href="#/">ClaimBench</a>
          <span aria-hidden="true"> / </span>
          <span aria-current="page">How it is built</span>
        </nav>
        <header className="page-head">
          <h1>How ClaimBench is built</h1>
        </header>
      </div>
      <Engineering meta={meta} sweep={sweep} />
      <Story />
      <Writing meta={meta} />
    </>
  );
}
