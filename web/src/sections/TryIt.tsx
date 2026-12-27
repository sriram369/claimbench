import { AgentPrompt } from "@/components/AgentPrompt";
import { TryCommands } from "@/components/TryCommands";

export function TryIt() {
  return (
    <section id="try" aria-labelledby="try-title" className="section g">
      <div className="stitle">
        <h2 id="try-title">Try it yourself.</h2>
        <p>
          ClaimBench runs in a terminal on your computer. The first command is free and needs no account.{" "}
          <span>To test a real AI model you use your own API key, so you pay your model provider directly.</span>
        </p>
      </div>
      <TryCommands />
      <AgentPrompt />
    </section>
  );
}
