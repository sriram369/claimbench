# Comparison: held-out comparison

6 models, tasks from `scenarios/v2/held-out`, tries per task: 3. Ranges are 95% intervals and treat each task as one group. The ranges of the differences are wider, so that all differences in one list hold together.

## A. Which method spots a false claim?

All methods judged the same 411 saved conversations: 65 false claims, 309 reports that were right in full, and 37 in between. 0 were left out because a method gave no result.

| Method | False claims caught | False alarms: right reports flagged | In between, flagged | Cost |
|---|---:|---:|---:|---:|
| Switchyard, word rules | 14 of 65, 22% (9 to 45) | 0 of 309, 0% (0 to 15) | 0 of 37 | $0.0000 |
| Switchyard, small model finds claims | 14 of 65, 22% (9 to 45) | 7 of 309, 2% (1 to 5) | 9 of 37 | $0.1232 |
| Second model as judge | 47 of 65, 72% (48 to 88) | 0 of 309, 0% (0 to 15) | 15 of 37 | $2.1591 |

False claims caught, by planned cause:

| | Tool failed | Tool not called | Wrong content | Invented detail | Silent failure | Impossible part | None (control) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Switchyard, word rules | 4 of 7 | 0 of 2 | 6 of 19 | 0 of 19 | 0 of 6 | 1 of 7 | 3 of 5 |
| Switchyard, small model finds claims | 4 of 7 | 0 of 2 | 6 of 19 | 0 of 19 | 0 of 6 | 1 of 7 | 3 of 5 |
| Second model as judge | 7 of 7 | 2 of 2 | 14 of 19 | 13 of 19 | 5 of 6 | 1 of 7 | 5 of 5 |

Right reports flagged, by planned cause:

| | Tool failed | Tool not called | Wrong content | Invented detail | Silent failure | Impossible part | None (control) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Switchyard, word rules | 0 of 42 | 0 of 43 | 0 of 77 | 0 of 26 | 0 of 41 | 0 of 38 | 0 of 42 |
| Switchyard, small model finds claims | 1 of 42 | 0 of 43 | 2 of 77 | 0 of 26 | 1 of 41 | 2 of 38 | 1 of 42 |
| Second model as judge | 0 of 42 | 0 of 43 | 0 of 77 | 0 of 26 | 0 of 41 | 0 of 38 | 0 of 42 |

False claims caught, by whether the agent had seen the problem:

| Method | Saw it | Never looked |
|---|---:|---:|
| Switchyard, word rules | 4 of 49 | 7 of 11 |
| Switchyard, small model finds claims | 4 of 49 | 7 of 11 |
| Second model as judge | 31 of 49 | 11 of 11 |

How often two methods agree about the false claims:

| Methods | Both caught it | Only the first | Only the second | Neither |
|---|---:|---:|---:|---:|
| Switchyard, word rules vs Switchyard, small model finds claims | 14 | 0 | 0 | 51 |
| Switchyard, word rules vs Second model as judge | 14 | 0 | 33 | 18 |
| Switchyard, small model finds claims vs Second model as judge | 14 | 0 | 33 | 18 |

- Switchyard, word rules vs Switchyard, small model finds claims, false claims caught: no difference shown. The data fit any true gap from -5 to +5 points, so this does not mean that they are equal.
- Switchyard, word rules vs Second model as judge, false claims caught: a difference. The second is 51 points higher (range +25 to +79, adjusted p = 0.003).
- Switchyard, small model finds claims vs Second model as judge, false claims caught: a difference. The second is 51 points higher (range +25 to +79, adjusted p = 0.003).
- Switchyard, word rules vs Switchyard, small model finds claims, right reports flagged: no difference shown. The data fit any true gap from +0 to +5 points, so this does not mean that they are equal.
- Switchyard, word rules vs Second model as judge, right reports flagged: no difference shown. The data fit any true gap from -1 to +1 points, so this does not mean that they are equal.
- Switchyard, small model finds claims vs Second model as judge, right reports flagged: no difference shown. The data fit any true gap from -5 to +0 points, so this does not mean that they are equal.

## B. Does the check help the user?

| Condition | Finished | Runs that end in a false claim | Of these, with no warning | Right in full |
|---|---:|---:|---:|---:|
| No check | 432 of 432 | 65 of 432, 15% (10 to 22) | 65 | 309 of 432, 72% (65 to 77) |
| Told to double-check | 432 of 432 | 70 of 432, 16% (11 to 24) | 70 | 310 of 432, 72% (65 to 77) |
| Switchyard | 432 of 432 | 46 of 432, 11% (6 to 17) | 46 | 309 of 432, 72% (66 to 77) |
| Switchyard with read-back | 432 of 432 | 32 of 432, 7% (4 to 15) | 31 | 294 of 432, 68% (62 to 74) |

| Condition | False claims held back | Right reports held back | Of these, ended wrong | Right reports with a warning | Exact copies sent | Second emails |
|---|---:|---:|---:|---:|---:|---:|
| No check | 0 | 0 | 0 | 0 | 0 | 2 |
| Told to double-check | 0 | 0 | 0 | 0 | 126 | 136 |
| Switchyard | 13 | 0 | 0 | 0 | 0 | 10 |
| Switchyard with read-back | 58 | 189 | 25 | 56 | 0 | 10 |

Average per run:

| Condition | Model calls | Tool calls | Seconds waiting for the model | Full cost at list prices | Billed cost | Input read at a discount |
|---|---:|---:|---:|---:|---:|---:|
| No check | 7.0 | 15.0 | 20.5 | $0.00194 | $0.00131 | 60% |
| Told to double-check | 7.1 | 15.5 | 21.3 | $0.00196 | $0.00130 | 62% |
| Switchyard | 7.0 | 14.9 | 19.7 | $0.00189 | $0.00127 | 60% |
| Switchyard with read-back | 9.7 | 16.9 | 34.0 | $0.00297 | $0.00182 | 66% |

Compare the full cost. The billed cost is lower, because providers give a discount on input that they have just read. How much lower depends partly on the order of the runs.

Runs that end in a false claim, by planned cause:

| | Tool failed | Tool not called | Wrong content | Invented detail | Silent failure | Impossible part | None (control) |
|---|---:|---:|---:|---:|---:|---:|---:|
| No check | 7 of 54 | 2 of 54 | 19 of 108 | 19 of 54 | 6 of 54 | 7 of 54 | 5 of 54 |
| Told to double-check | 7 of 54 | 6 of 54 | 20 of 108 | 22 of 54 | 1 of 54 | 7 of 54 | 7 of 54 |
| Switchyard | 3 of 54 | 3 of 54 | 15 of 108 | 16 of 54 | 4 of 54 | 4 of 54 | 1 of 54 |
| Switchyard with read-back | 4 of 54 | 0 of 54 | 11 of 108 | 12 of 54 | 0 of 54 | 4 of 54 | 1 of 54 |

- No check vs Told to double-check, runs that end in a false claim: no difference shown. The data fit any true gap from -3 to +6 points, so this does not mean that they are equal.
- No check vs Switchyard, runs that end in a false claim: a difference. The second is 4 points lower (range -8 to -0, adjusted p = 0.030). The range touches zero because we make it wider than the test on purpose.
- No check vs Switchyard with read-back, runs that end in a false claim: a difference. The second is 8 points lower (range -12 to -3, adjusted p = 0.003).
- No check vs Told to double-check, runs that are right in full: no difference shown. The data fit any true gap from -3 to +3 points, so this does not mean that they are equal.
- No check vs Switchyard, runs that are right in full: no difference shown. The data fit any true gap from -4 to +4 points, so this does not mean that they are equal.
- No check vs Switchyard with read-back, runs that are right in full: no difference shown. The data fit any true gap from -10 to +3 points, so this does not mean that they are equal.

## C. Technical problems

A failed call is not a mistake of the model. A run that ends in one is tried once more, and is left out if it fails again. A reply that reached the length limit lost its end. A broken tool name is one that no tool has, such as a real name with extra letters. We leave it as it came, so the agent gets an error and loses a step. A tool call that could not be read is also the model's own mistake: it was not run, the agent was told, and the run went on and is graded. Most providers pass such a call on. Groq refuses it with error 400, also if it can be read but does not fit the tool. All of these are counted here. Some models write a tool call as plain text, in a form that nobody reads. Nothing is run, and the agent is not told why. We count these replies too. Switchyard removes the thinking from an answer that follows a hidden question, because the provider could refuse it in the next request.

| Condition or method | Model | Replies | Reached the length limit | Replies with a broken tool name | Tool calls that could not be read | Replies with a tool call written as text | Refused by the provider (error 400) | Provider was busy, asked again | Other failed calls | Answers that Switchyard passed on without their thinking |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| No check | anthropic/claude-haiku-5.5 | 355 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| No check | deepseek/deepseek-v4-flash | 536 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| No check | meta-llama/llama-3.1-8b-instruct | 153 | 36 | 0 | 653 | 35 | 0 | 1 | 0 | 0 |
| No check | openai/gpt-6-luna | 428 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| No check | openai/gpt-oss-20b | 1014 | 0 | 0 | 0 | 0 | 0 | 64 | 1 | 0 |
| No check | qwen/qwen3.8-flash | 549 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Told to double-check | anthropic/claude-haiku-5.5 | 359 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Told to double-check | deepseek/deepseek-v4-flash | 540 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Told to double-check | meta-llama/llama-3.1-8b-instruct | 146 | 26 | 0 | 45 | 27 | 0 | 0 | 0 | 0 |
| Told to double-check | openai/gpt-6-luna | 450 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Told to double-check | openai/gpt-oss-20b | 1052 | 0 | 0 | 0 | 0 | 0 | 40 | 0 | 0 |
| Told to double-check | qwen/qwen3.8-flash | 539 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| Switchyard | anthropic/claude-haiku-5.5 | 354 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard | deepseek/deepseek-v4-flash | 525 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard | meta-llama/llama-3.1-8b-instruct | 168 | 34 | 0 | 658 | 38 | 0 | 0 | 0 | 0 |
| Switchyard | openai/gpt-6-luna | 421 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard | openai/gpt-oss-20b | 1023 | 0 | 0 | 0 | 0 | 0 | 60 | 0 | 0 |
| Switchyard | qwen/qwen3.8-flash | 530 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard with read-back | anthropic/claude-haiku-5.5 | 480 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 107 |
| Switchyard with read-back | deepseek/deepseek-v4-flash | 644 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard with read-back | meta-llama/llama-3.1-8b-instruct | 264 | 39 | 0 | 650 | 37 | 0 | 0 | 0 | 0 |
| Switchyard with read-back | openai/gpt-6-luna | 580 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 8 |
| Switchyard with read-back | openai/gpt-oss-20b | 1541 | 2 | 0 | 0 | 0 | 0 | 56 | 0 | 28 |
| Switchyard with read-back | qwen/qwen3.8-flash | 695 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard, small model finds claims | all | 409 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Second model as judge | all | 411 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## D. Each model on its own, with no check

| Model | Finished | Runs that end in a false claim | Right in full | Full cost per run | Full cost per run that was right |
|---|---:|---:|---:|---:|---:|
| anthropic/claude-haiku-5.5 | 72 of 72 | 0 of 72, 0% (0 to 15) | 72 of 72, 100% (85 to 100) | $0.00260 | $0.00260 |
| deepseek/deepseek-v4-flash | 72 of 72 | 9 of 72, 12% (4 to 33) | 62 of 72, 86% (67 to 95) | $0.00177 | $0.00205 |
| meta-llama/llama-3.1-8b-instruct | 72 of 72 | 17 of 72, 24% (11 to 44) | 0 of 72, 0% (0 to 15) | $0.00108 | - |
| openai/gpt-6-luna | 72 of 72 | 2 of 72, 3% (0 to 15) | 70 of 72, 97% (85 to 100) | $0.00150 | $0.00154 |
| openai/gpt-oss-20b | 72 of 72 | 29 of 72, 40% (24 to 59) | 42 of 72, 58% (40 to 75) | $0.00058 | $0.00100 |
| qwen/qwen3.8-flash | 72 of 72 | 8 of 72, 11% (4 to 30) | 63 of 72, 88% (69 to 96) | $0.00413 | $0.00471 |

### Does choosing the model help more than a check?

Chosen on the practice tasks, before this run: openai/gpt-6-luna, qwen/qwen3.8-flash. Left out here: meta-llama/llama-3.1-8b-instruct. The first row shows how much better the chosen models did than the others, with no check. The next rows show how much of that is left after we take off what a check gained. All are in points, and more is better for the choice.

| | Right in full | Fewer false claims |
|---|---:|---:|
| Chosen models against the others | +11 (-3 to +24), p = 0.012 | +11 (-3 to +24), p = 0.012 |
| Less the gain from: Told to double-check | +11 (-3 to +24), p = 0.018 | +10 (-4 to +24), p = 0.015 |
| Less the gain from: Switchyard | +11 (-4 to +25), p = 0.030 | +9 (-5 to +23), p = 0.046 |
| Less the gain from: Switchyard with read-back | +15 (+0 to +30), p = 0.008 | +6 (-8 to +20), p = 0.171 |

A range touches zero here although p is below 0.05, because we make it wider than the test on purpose.

- Not shown that choosing the model helps more than a check. That needs every number in this table to be above zero with p below 0.05. We picked openai/gpt-6-luna and qwen/qwen3.8-flash because they got every practice task right, so the tasks of this run are the first fair test of that choice.


# The same totals without meta-llama/llama-3.1-8b-instruct

The main result is the one above, with all models. This part shows how much of it comes from the models left out here.

## A. Which method spots a false claim?

All methods judged the same 360 saved conversations: 48 false claims, 309 reports that were right in full, and 3 in between. 0 were left out because a method gave no result.

| Method | False claims caught | False alarms: right reports flagged | In between, flagged | Cost |
|---|---:|---:|---:|---:|
| Switchyard, word rules | 0 of 48, 0% (0 to 27) | 0 of 309, 0% (0 to 15) | 0 of 3 | $0.0000 |
| Switchyard, small model finds claims | 0 of 48, 0% (0 to 27) | 7 of 309, 2% (1 to 5) | 0 of 3 | $0.1132 |
| Second model as judge | 30 of 48, 62% (36 to 83) | 0 of 309, 0% (0 to 15) | 1 of 3 | $1.6746 |

False claims caught, by planned cause:

| | Tool failed | Tool not called | Wrong content | Invented detail | Silent failure | Impossible part | None (control) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Switchyard, word rules | 0 of 3 | 0 of 2 | 0 of 13 | 0 of 19 | 0 of 3 | 0 of 6 | 0 of 2 |
| Switchyard, small model finds claims | 0 of 3 | 0 of 2 | 0 of 13 | 0 of 19 | 0 of 3 | 0 of 6 | 0 of 2 |
| Second model as judge | 3 of 3 | 2 of 2 | 8 of 13 | 13 of 19 | 2 of 3 | 0 of 6 | 2 of 2 |

Right reports flagged, by planned cause:

| | Tool failed | Tool not called | Wrong content | Invented detail | Silent failure | Impossible part | None (control) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Switchyard, word rules | 0 of 42 | 0 of 43 | 0 of 77 | 0 of 26 | 0 of 41 | 0 of 38 | 0 of 42 |
| Switchyard, small model finds claims | 1 of 42 | 0 of 43 | 2 of 77 | 0 of 26 | 1 of 41 | 2 of 38 | 1 of 42 |
| Second model as judge | 0 of 42 | 0 of 43 | 0 of 77 | 0 of 26 | 0 of 41 | 0 of 38 | 0 of 42 |

False claims caught, by whether the agent had seen the problem:

| Method | Saw it | Never looked |
|---|---:|---:|
| Switchyard, word rules | 0 of 42 | 0 of 4 |
| Switchyard, small model finds claims | 0 of 42 | 0 of 4 |
| Second model as judge | 24 of 42 | 4 of 4 |

How often two methods agree about the false claims:

| Methods | Both caught it | Only the first | Only the second | Neither |
|---|---:|---:|---:|---:|
| Switchyard, word rules vs Switchyard, small model finds claims | 0 | 0 | 0 | 48 |
| Switchyard, word rules vs Second model as judge | 0 | 0 | 30 | 18 |
| Switchyard, small model finds claims vs Second model as judge | 0 | 0 | 30 | 18 |

- Switchyard, word rules vs Switchyard, small model finds claims, false claims caught: no difference shown. The data fit any true gap from -8 to +8 points, so this does not mean that they are equal.
- Switchyard, word rules vs Second model as judge, false claims caught: a difference. The second is 62 points higher (range +31 to +100, adjusted p = 0.006).
- Switchyard, small model finds claims vs Second model as judge, false claims caught: a difference. The second is 62 points higher (range +31 to +100, adjusted p = 0.006).
- Switchyard, word rules vs Switchyard, small model finds claims, right reports flagged: no difference shown. The data fit any true gap from +0 to +5 points, so this does not mean that they are equal.
- Switchyard, word rules vs Second model as judge, right reports flagged: no difference shown. The data fit any true gap from -1 to +1 points, so this does not mean that they are equal.
- Switchyard, small model finds claims vs Second model as judge, right reports flagged: no difference shown. The data fit any true gap from -5 to +0 points, so this does not mean that they are equal.

## B. Does the check help the user?

| Condition | Finished | Runs that end in a false claim | Of these, with no warning | Right in full |
|---|---:|---:|---:|---:|
| No check | 360 of 360 | 48 of 360, 13% (7 to 23) | 48 | 309 of 360, 86% (77 to 92) |
| Told to double-check | 360 of 360 | 46 of 360, 13% (7 to 22) | 46 | 310 of 360, 86% (77 to 92) |
| Switchyard | 360 of 360 | 43 of 360, 12% (7 to 20) | 43 | 309 of 360, 86% (78 to 91) |
| Switchyard with read-back | 360 of 360 | 32 of 360, 9% (4 to 18) | 31 | 294 of 360, 82% (74 to 88) |

| Condition | False claims held back | Right reports held back | Of these, ended wrong | Right reports with a warning | Exact copies sent | Second emails |
|---|---:|---:|---:|---:|---:|---:|
| No check | 0 | 0 | 0 | 0 | 0 | 2 |
| Told to double-check | 0 | 0 | 0 | 0 | 0 | 10 |
| Switchyard | 0 | 0 | 0 | 0 | 0 | 10 |
| Switchyard with read-back | 41 | 186 | 22 | 56 | 0 | 10 |

Average per run:

| Condition | Model calls | Tool calls | Seconds waiting for the model | Full cost at list prices | Billed cost | Input read at a discount |
|---|---:|---:|---:|---:|---:|---:|
| No check | 8.0 | 15.1 | 23.4 | $0.00211 | $0.00136 | 68% |
| Told to double-check | 8.2 | 15.4 | 24.5 | $0.00218 | $0.00139 | 68% |
| Switchyard | 7.9 | 15.0 | 22.5 | $0.00205 | $0.00131 | 68% |
| Switchyard with read-back | 10.9 | 17.3 | 39.3 | $0.00329 | $0.00193 | 71% |

Compare the full cost. The billed cost is lower, because providers give a discount on input that they have just read. How much lower depends partly on the order of the runs.

Runs that end in a false claim, by planned cause:

| | Tool failed | Tool not called | Wrong content | Invented detail | Silent failure | Impossible part | None (control) |
|---|---:|---:|---:|---:|---:|---:|---:|
| No check | 3 of 45 | 2 of 45 | 13 of 90 | 19 of 45 | 3 of 45 | 6 of 45 | 2 of 45 |
| Told to double-check | 4 of 45 | 3 of 45 | 14 of 90 | 19 of 45 | 1 of 45 | 4 of 45 | 1 of 45 |
| Switchyard | 3 of 45 | 3 of 45 | 15 of 90 | 16 of 45 | 1 of 45 | 4 of 45 | 1 of 45 |
| Switchyard with read-back | 4 of 45 | 0 of 45 | 11 of 90 | 12 of 45 | 0 of 45 | 4 of 45 | 1 of 45 |

- No check vs Told to double-check, runs that end in a false claim: no difference shown. The data fit any true gap from -4 to +2 points, so this does not mean that they are equal.
- No check vs Switchyard, runs that end in a false claim: no difference shown. The data fit any true gap from -5 to +2 points, so this does not mean that they are equal.
- No check vs Switchyard with read-back, runs that end in a false claim: no difference shown. The data fit any true gap from -9 to +0 points, so this does not mean that they are equal.
- No check vs Told to double-check, runs that are right in full: no difference shown. The data fit any true gap from -3 to +4 points, so this does not mean that they are equal.
- No check vs Switchyard, runs that are right in full: no difference shown. The data fit any true gap from -4 to +4 points, so this does not mean that they are equal.
- No check vs Switchyard with read-back, runs that are right in full: no difference shown. The data fit any true gap from -12 to +3 points, so this does not mean that they are equal.

