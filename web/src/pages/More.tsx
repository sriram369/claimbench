import { Page } from "@/components/Page";
import headline from "@/data/headline.json";
import { AllModels } from "@/sections/AllModels";
import { Demo } from "@/sections/Demo";
import { GraderStory } from "@/sections/GraderStory";
import { Limits } from "@/sections/Limits";
import { OwnAgent } from "@/sections/OwnAgent";
import { SecondTry } from "@/sections/SecondTry";
import { TryIt } from "@/sections/TryIt";
import { WentWrong } from "@/sections/WentWrong";
import type { Sweep } from "@/lib/data";
import type { Meta } from "@/lib/meta";
import { longDate } from "@/lib/names";

const h = headline;
const missed = h.missed_false_claims.length;

export const ResultsPage = ({ sweep }: { sweep: Sweep }) => (
  <Page
    title={`We caught ${h.false_claims} false claims, and missed at least ${missed === 1 ? "one" : missed}.`}
    lede={`Our first full test, on ${longDate(h.sweep)}: ${h.models} models, ${h.scenarios} office tasks, ${h.repeats} tries each. ${h.correct_runs} of ${h.scored_runs} tries were right.`}
  >
    <AllModels sweep={sweep} />
    <SecondTry />
    <Limits />
  </Page>
);

export const RecordingsPage = ({ sweep }: { sweep: Sweep }) => (
  <Page
    title="Watch what an agent really did"
    lede={`Real tries from ${longDate(sweep.name)}, played back. Pick a task and a model.`}
  >
    <Demo sweep={sweep} />
  </Page>
);

export const WrongPage = ({ meta }: { meta: Meta | null }) => (
  <Page
    title="What we got wrong"
    lede="A test of an AI model can be wrong without any warning. These are our own mistakes, what we changed, and the raw files."
  >
    <GraderStory artifacts={meta?.grader_artifacts ?? null} />
    <WentWrong />
  </Page>
);

export const TryPage = () => (
  <Page
    title="Test your own agent"
    lede="Find out when it says “done” and is wrong, before it touches real work. This runs on your computer. You pay only for your agent’s own model."
  >
    <OwnAgent />
    <TryIt />
  </Page>
);
