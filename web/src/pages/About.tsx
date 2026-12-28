import { Page } from "@/components/Page";
import { HowItWorks } from "@/sections/HowItWorks";
import { Engineering } from "@/sections/Engineering";
import { Story } from "@/sections/Story";
import { Writing } from "@/sections/Writing";
import type { Meta } from "@/lib/meta";

/** The deeper page: how ClaimBench is built, how it changed, and the longer notes. */
export const AboutPage = ({ meta, sweep }: { meta: Meta | null; sweep: string }) => (
  <Page
    title="How ClaimBench works"
    lede="It never takes the agent’s word for it. It looks at the files, emails and calendar that the agent left behind."
  >
    <HowItWorks />
    <Engineering meta={meta} sweep={sweep} />
    <Story />
    <Writing meta={meta} />
  </Page>
);
