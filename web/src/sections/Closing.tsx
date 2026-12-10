import { Cmd } from "@/components/Cmd";
import type { Meta } from "@/sections/Engineering";
import { code, REPO, scrollToSection } from "@/lib/site";

export function Writing({ meta }: { meta: Meta | null }) {
  const notes = [...(meta?.research ?? [])].sort((a, b) => b.date.localeCompare(a.date));
  if (!notes.length) return null;
  return (
    <section id="writing" className="section" aria-labelledby="writing-title">
      <div className="column">
        <p className="kicker">Writing</p>
        <h2 id="writing-title" className="display h2">
          Research notes
        </h2>
        <div className="writing">
          {notes.map((note) => (
            <a key={note.path} className="post" href={code(note.path)} rel="noopener">
              <span className="post-title">{note.title}</span>
              <span className="post-date">{note.date}</span>
            </a>
          ))}
        </div>
      </div>
    </section>
  );
}

export function Close() {
  return (
    <section className="close" aria-labelledby="close-title">
      <div className="column">
        <h2 id="close-title" className="display">
          Trust the state,
          <br />
          not the story.
        </h2>
        <div className="hero-actions">
          <button type="button" className="btn btn-primary" onClick={() => scrollToSection("demo")}>
            Watch a real run
          </button>
          <a className="btn" href={REPO} rel="noopener">
            View on GitHub
          </a>
        </div>
        <div className="hero-actions">
          <Cmd />
        </div>
      </div>
    </section>
  );
}
