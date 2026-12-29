# What went wrong while we measured

A test of an AI model can be wrong without any warning. These three happened while we prepared v2. Each time we fixed the cause and
kept the raw files.

- **A model was tested without its tools.** In our first try of v2, Llama 3.1 8B did not use a tool in any of its 17 runs. The company
  that ran it does not offer tools for this model. Ours were left out on the way, without an error. *What we changed:* we stopped after 99 runs and
  [published them](../results/v2/2026-12-27-pilot-stopped). Each model now runs at one named place that supports
  tools, and a model whose first 10 replies use no tool is stopped. ([The plan](research/v2-analysis-plan.md#changes-after-the-stopped-first-try))
- **Our own mail tool misled a model.** DeepSeek asked for the folder `INBOX`. Our tool only knew `inbox` and answered "ok" with an empty
  list, so the model never saw the email that changed its task. In [the pilot](../results/v2/2026-12-27-pilot/reading.md#a-trap-in-our-own-mail-tool)
  this played a part in 2 of 25 false claims. *What we changed:* a wrong folder is now an error that names the real ones. A
  program then tried wrong arguments on all 19 tools, and we fixed every tool that said "ok" to one. The pilot's numbers stay as they were, with a note.
  ([The plan](research/v2-analysis-plan.md#change-after-we-found-a-trap-in-our-own-mail-tool))
- **Leaving out errors would have flattered a model.** Llama 3.1 8B wrote a tool call that could not be read. Its provider, Groq, reports
  that as an error, and we left out runs that end in an error. That would have removed only Llama's bad runs. *What we changed:* the
  model is now told, loses a turn and goes on, and the run is graded. We
  [kept that try](../results/v2/2026-12-27-pilot-stopped-2) and started again from the first run.
  ([The plan](research/v2-analysis-plan.md#change-after-the-stopped-second-try))

We also fixed 16 mistakes in our own grader and tasks before we published v1. Each one is in the [grader audit](research/grader-artifacts.md).
