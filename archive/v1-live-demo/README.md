# The v1 live demo (archived)

**Not deployed, not packaged, not part of the test run.** Kept as history of ClaimBench v1
(release 0.3.0 and the fixes after it, git tag `v1`).

**What it was.** A small server function behind the website. A visitor picked a task and pressed a
button, and the site ran a real AI model on it and graded the result.

**Why v2 replaced it.** Every visitor's run was paid for with the author's own key. The function had
limits (five runs per visitor every ten minutes, 100 runs and $0.25 a day per running copy), but a
public page that spends one person's money is the wrong design, however small the amounts. In v2 the
site only replays recorded runs, and anyone who wants to test a model uses their own key from the
command line.

| File | What it is |
|---|---|
| `run.py` | The function that served `POST /api/run` |
| `test_live_endpoint.py` | Its offline tests |

Only the file locations inside these two files were changed when they moved here. The tests still run
if you ask for them: `pytest archive/v1-live-demo`.
