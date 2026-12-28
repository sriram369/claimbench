import { CatchIt } from "@/sections/home/CatchIt";
import { Decisions } from "@/sections/home/Decisions";
import { ModelTable } from "@/sections/home/ModelTable";
import { Recording } from "@/sections/home/Recording";
import { ToolStory } from "@/sections/home/ToolStory";
import { YourAgent } from "@/sections/home/YourAgent";

/** Needs no fetch: every number is built in, so the first screen is there at once. */
export function HomePage() {
  return (
    <div className="wide sheet">
      <section aria-labelledby="hero-title" className="opening">
        <h1 id="hero-title">The agent said “done”. It wasn’t.</h1>
        <p>ClaimBench gives an AI agent a practice job, then opens the inbox, files and calendar to see if what it said is true.</p>
        <Recording />
      </section>
      <CatchIt />
      <ModelTable />
      <Decisions />
      <YourAgent />
      <ToolStory />
    </div>
  );
}
