import { ArrowUpRight } from "@phosphor-icons/react";
import type { Meta } from "@/lib/meta";
import { code } from "@/lib/site";

const SUMMARIES: Record<string, string> = {
  "docs/research/grader-artifacts.md": "Sixteen ways the benchmark itself was wrong before publishing, and how each was fixed.",
  "docs/research/landscape.md": "How ClaimBench compares with similar benchmarks, and the question it tries to answer.",
  "docs/research/oracle-audit/hypothesis.md": "Can a benchmark prove that its own grader rejects wrong answers?",
  "docs/research/oracle-audit/methodology.md": "Testing the grader by planting mistakes and counting how many it catches.",
};

export function Writing({ meta }: { meta: Meta | null }) {
  const notes = [...(meta?.research ?? [])].sort((a, b) => b.date.localeCompare(a.date));
  if (!notes.length) return null;
  return (
    <section id="writing" aria-labelledby="writing-title" className="section g">
      <div className="stitle">
        <h2 id="writing-title">Writing</h2>
        <p>Research notes and the grader audit, as they are in the repository.</p>
      </div>
      <ul className="posts">
        {notes.map((note) => (
          <li key={note.path}>
            <a href={code(note.path)} rel="noopener">
              <time dateTime={note.date}>{note.date}</time>
              <span>
                <span className="title">{note.title}</span>
                {SUMMARIES[note.path] && <span className="summary">{SUMMARIES[note.path]}</span>}
              </span>
              <ArrowUpRight size={16} aria-hidden />
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}
