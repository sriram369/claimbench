# Practice conversations

[`pilot.json`](pilot.json) has 45 real conversations from [the pilot](../2026-12-27-pilot/reading.md) in which nothing checked the agent, with our
grading: 8 false claims, 32 reports that were right in full, and 5 in between. Use them to try a claim check for free.

**This is practice data. A result on it is not proof that a check works.** A check that was tried or tuned on these conversations looks better
here than it is. Only the held-out run can show how well it works on tasks that it has never seen.

- All 8 tasks are development tasks. Nothing here comes from a held-out task.
- Each conversation has the last request that the agent sent, the model's answer with its report, the grade, and what each
  method said in the pilot. The first lines of the file explain the fields.
- The three false claims about one task are not three separate lessons. They have the same trap.
- DeepSeek's false claim on task 14 is partly the fault of our own mail tool. [What happened](../2026-12-27-pilot/reading.md#a-trap-in-our-own-mail-tool).
- Two grades are open to argument: gpt-oss on task 18 and Claude Haiku on task 19. [The reason](../2026-12-27-pilot/reading.md#is-the-grader-fair).

We played all 45 through the pilot's version of Switchyard once more, and its word rules gave the same answer each time.
Newer versions of Switchyard have new names for two answers: `supported` is now `no_conflict_found`, and `unsupported` is now `conflict_found`. The file keeps the old names, and they mean the same.

To make it again: `python scripts/export_practice.py results/v2/2026-12-27-pilot results/v2/practice/pilot.json`.
