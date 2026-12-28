import type { ReactNode } from "react";
import { Benchmarks } from "@/sections/Benchmarks";
import { Demo } from "@/sections/Demo";
import { Found } from "@/sections/Found";
import { Limits } from "@/sections/Limits";
import { Loop } from "@/sections/Loop";
import { OwnAgent } from "@/sections/OwnAgent";
import { Proof } from "@/sections/Proof";
import { TryIt } from "@/sections/TryIt";
import { WentWrong } from "@/sections/WentWrong";
import type { Sweep } from "@/lib/data";
import type { Meta } from "@/lib/meta";

function Page({ title, children }: { title: string; children: ReactNode }) {
  return (
    <>
      <div className="page about-head g">
        <nav className="crumbs" aria-label="Breadcrumb">
          <a href="#/">ClaimBench</a>
          <span aria-hidden="true"> / </span>
          <span aria-current="page">{title}</span>
        </nav>
        <header className="page-head">
          <h1>{title}</h1>
        </header>
      </div>
      {children}
    </>
  );
}

export const ResultsPage = ({ sweep, meta }: { sweep: Sweep; meta: Meta | null }) => (
  <Page title="Results">
    <Found />
    <Benchmarks sweep={sweep} />
    <Proof artifacts={meta?.grader_artifacts ?? null} />
    <Limits />
    <Loop />
  </Page>
);

export const RecordingsPage = ({ sweep }: { sweep: Sweep }) => (
  <Page title="Recordings">
    <Demo sweep={sweep} />
  </Page>
);

export const WrongPage = () => (
  <Page title="What we got wrong">
    <WentWrong />
  </Page>
);

export const TryPage = () => (
  <Page title="Test an agent">
    <TryIt />
    <OwnAgent />
  </Page>
);
