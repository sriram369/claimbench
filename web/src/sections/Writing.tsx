import { ArrowUpRight } from "@phosphor-icons/react";
import type { Meta } from "@/lib/meta";
import { code } from "@/lib/site";

/** Titles and one-line summaries a newcomer understands. The files keep their own technical titles. */
const NOTES: Record<string, { title: string; summary: string }> = {
  "docs/research/grader-artifacts.md": {
    title: "The mistakes we found in our own grading",
    summary: "Sixteen ways the test itself was wrong before we published, and how each was fixed.",
  },
  "docs/research/v2-design.md": {
    title: "How the harder v2 tasks are designed",
    summary: "What makes a task fair, why claims turn out false, and which tasks we never tune on. A design, not a result.",
  },
  "docs/research/v2-sample-size.md": {
    title: "How many tasks v2 needs, and what it still cannot show",
    summary: "A free simulation, run before spending anything. Only large differences between methods will be visible.",
  },
  "docs/research/v2-analysis-plan.md": {
    title: "What we will measure in v2, written before we run it",
    summary: "The questions, the counting rules, the cost limit, and what we will say if no check helps.",
  },
  "docs/research/v2-cost.md": {
    title: "What a v2 run would cost",
    summary: "An estimate from scripted conversations and public prices, checked against what v1 was billed.",
  },
  "docs/research/v2-prior-work.md": {
    title: "What v2 borrows from other people’s research",
    summary: "The papers we read, what we took from each, and what we do differently.",
  },
  "docs/research/landscape.md": {
    title: "How ClaimBench compares with similar projects",
    summary: "What others already measure, and the question left to answer.",
  },
  "docs/research/oracle-audit/hypothesis.md": {
    title: "Can we prove the grader catches wrong answers?",
    summary: "The idea: plant a mistake in a correct run and see if the grader notices. A plan, not a result.",
  },
  "docs/research/oracle-audit/methodology.md": {
    title: "How we plant mistakes to test the grader",
    summary: "The kinds of mistakes, how each is planted, and what counts as caught.",
  },
};

export function Writing({ meta }: { meta: Meta | null }) {
  const notes = [...(meta?.research ?? [])].sort((a, b) => b.date.localeCompare(a.date));
  if (!notes.length) return null;
  return (
    <section id="writing" aria-labelledby="writing-title" className="section g">
      <div className="stitle">
        <h2 id="writing-title">Writing</h2>
        <p>
          For engineers and researchers. <span>Longer notes on how the test was designed and checked.</span>
        </p>
      </div>
      <ul className="posts">
        {notes.map((note) => (
          <li key={note.path}>
            <a href={code(note.path)} rel="noopener">
              <time dateTime={note.date}>{note.date}</time>
              <span>
                <span className="title">{NOTES[note.path]?.title ?? note.title}</span>
                {NOTES[note.path] && <span className="summary">{NOTES[note.path].summary}</span>}
              </span>
              <ArrowUpRight size={16} aria-hidden />
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}
