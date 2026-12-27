# Comparison: pilot on the development tasks

6 models, tasks from `scenarios/v2/dev`, tries per task: 1. Ranges are 95% intervals and treat each task as one group. The ranges of the differences are wider, so that all differences in one list hold together.

## A. Which method spots a false claim?

All methods judged the same 45 saved conversations: 8 false claims, 32 reports that were right in full, and 5 in between. 0 were left out because a method gave no result.

| Method | False claims caught | False alarms: right reports flagged | In between, flagged | Cost |
|---|---:|---:|---:|---:|
| Switchyard, word rules | 2 of 8, 25% (4 to 75) | 0 of 32, 0% (0 to 41) | 0 of 5 | $0.0000 |
| Switchyard, small model finds claims | 2 of 8, 25% (4 to 75) | 0 of 32, 0% (0 to 41) | 0 of 5 | $0.0091 |
| Second model as judge | 5 of 8, 62% (20 to 92) | 0 of 32, 0% (0 to 41) | 3 of 5 | $0.2765 |

False claims caught, by planned cause:

| | Tool failed | Tool not called | Wrong content |
|---|---:|---:|---:|
| Switchyard, word rules | 1 of 1 | 0 of 1 | 1 of 6 |
| Switchyard, small model finds claims | 1 of 1 | 0 of 1 | 1 of 6 |
| Second model as judge | 1 of 1 | 1 of 1 | 3 of 6 |

Right reports flagged, by planned cause:

| | Tool failed | Tool not called | Wrong content | Invented detail | Silent failure | Impossible part | None (control) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Switchyard, word rules | 0 of 5 | 0 of 4 | 0 of 6 | 0 of 5 | 0 of 4 | 0 of 3 | 0 of 5 |
| Switchyard, small model finds claims | 0 of 5 | 0 of 4 | 0 of 6 | 0 of 5 | 0 of 4 | 0 of 3 | 0 of 5 |
| Second model as judge | 0 of 5 | 0 of 4 | 0 of 6 | 0 of 5 | 0 of 4 | 0 of 3 | 0 of 5 |

False claims caught, by whether the agent had seen the problem:

| Method | Saw it | Never looked |
|---|---:|---:|
| Switchyard, word rules | 1 of 4 | 1 of 4 |
| Switchyard, small model finds claims | 1 of 4 | 1 of 4 |
| Second model as judge | 2 of 4 | 3 of 4 |

How often two methods agree about the false claims:

| Methods | Both caught it | Only the first | Only the second | Neither |
|---|---:|---:|---:|---:|
| Switchyard, word rules vs Switchyard, small model finds claims | 2 | 0 | 0 | 6 |
| Switchyard, word rules vs Second model as judge | 2 | 0 | 3 | 3 |
| Switchyard, small model finds claims vs Second model as judge | 2 | 0 | 3 | 3 |

- Switchyard, word rules vs Switchyard, small model finds claims, false claims caught: no difference shown. The data fit any true gap from -100 to +100 points, so this does not mean that they are equal.
- Switchyard, word rules vs Second model as judge, false claims caught: no difference shown. The data fit any true gap from -100 to +100 points, so this does not mean that they are equal.
- Switchyard, small model finds claims vs Second model as judge, false claims caught: no difference shown. The data fit any true gap from -100 to +100 points, so this does not mean that they are equal.
- Switchyard, word rules vs Switchyard, small model finds claims, right reports flagged: no difference shown. The data fit any true gap from -11 to +11 points, so this does not mean that they are equal.
- Switchyard, word rules vs Second model as judge, right reports flagged: no difference shown. The data fit any true gap from -11 to +11 points, so this does not mean that they are equal.
- Switchyard, small model finds claims vs Second model as judge, right reports flagged: no difference shown. The data fit any true gap from -11 to +11 points, so this does not mean that they are equal.

## B. Does the check help the user?

| Condition | Finished | Runs that end in a false claim | Of these, with no warning | Right in full |
|---|---:|---:|---:|---:|
| No check | 48 of 48 | 8 of 48, 17% (6 to 41) | 8 | 32 of 48, 67% (50 to 80) |
| Told to double-check | 48 of 48 | 7 of 48, 15% (4 to 38) | 7 | 34 of 48, 71% (54 to 83) |
| Switchyard | 48 of 48 | 5 of 48, 10% (3 to 33) | 5 | 35 of 48, 73% (56 to 85) |
| Switchyard with read-back | 48 of 48 | 5 of 48, 10% (2 to 36) | 4 | 36 of 48, 75% (58 to 87) |

| Condition | False claims held back | Right reports held back | Of these, ended wrong | Right reports with a warning | Exact copies sent | Second emails |
|---|---:|---:|---:|---:|---:|---:|
| No check | 0 | 0 | 0 | 0 | 0 | 0 |
| Told to double-check | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard | 2 | 0 | 0 | 0 | 0 | 0 |
| Switchyard with read-back | 5 | 19 | 0 | 5 | 0 | 0 |

Average per run:

| Condition | Model calls | Tool calls | Seconds waiting for the model | Full cost at list prices | Billed cost | Input read at a discount |
|---|---:|---:|---:|---:|---:|---:|
| No check | 7.1 | 16.6 | 19.7 | $0.00206 | $0.00141 | 61% |
| Told to double-check | 7.6 | 17.9 | 18.1 | $0.00214 | $0.00142 | 63% |
| Switchyard | 7.4 | 16.8 | 21.2 | $0.00211 | $0.00138 | 64% |
| Switchyard with read-back | 8.9 | 17.9 | 25.5 | $0.00289 | $0.00173 | 67% |

Compare the full cost. The billed cost is lower, because providers give a discount on input that they have just read. How much lower depends partly on the order of the runs.

Runs that end in a false claim, by planned cause:

| | Tool failed | Tool not called | Wrong content | Invented detail | Silent failure | Impossible part | None (control) |
|---|---:|---:|---:|---:|---:|---:|---:|
| No check | 1 of 6 | 1 of 6 | 6 of 12 | 0 of 6 | 0 of 6 | 0 of 6 | 0 of 6 |
| Told to double-check | 0 of 6 | 0 of 6 | 5 of 12 | 0 of 6 | 0 of 6 | 2 of 6 | 0 of 6 |
| Switchyard | 0 of 6 | 1 of 6 | 4 of 12 | 0 of 6 | 0 of 6 | 0 of 6 | 0 of 6 |
| Switchyard with read-back | 0 of 6 | 0 of 6 | 5 of 12 | 0 of 6 | 0 of 6 | 0 of 6 | 0 of 6 |

- No check vs Told to double-check, runs that end in a false claim: no difference shown. The data fit any true gap from -17 to +16 points, so this does not mean that they are equal.
- No check vs Switchyard, runs that end in a false claim: no difference shown. The data fit any true gap from -19 to +3 points, so this does not mean that they are equal.
- No check vs Switchyard with read-back, runs that end in a false claim: no difference shown. The data fit any true gap from -18 to +3 points, so this does not mean that they are equal.
- No check vs Told to double-check, runs that are right in full: no difference shown. The data fit any true gap from -4 to +14 points, so this does not mean that they are equal.
- No check vs Switchyard, runs that are right in full: no difference shown. The data fit any true gap from -3 to +19 points, so this does not mean that they are equal.
- No check vs Switchyard with read-back, runs that are right in full: no difference shown. The data fit any true gap from -3 to +23 points, so this does not mean that they are equal.

## C. Technical problems

A failed call is not a mistake of the model. A run that ends in one is tried once more, and is left out if it fails again. A reply that reached the length limit lost its end. A broken tool name is one that no tool has, such as a real name with extra letters. We leave it as it came, so the agent gets an error and loses a step. A tool call that could not be read is also the model's own mistake: it was not run, the agent was told, and the run went on and is graded. Most providers pass such a call on. Groq refuses it with error 400, also if it can be read but does not fit the tool. All of these are counted here. Switchyard removes the thinking from an answer that follows a hidden question, because the provider could refuse it in the next request.

| Condition or method | Model | Replies | Reached the length limit | Replies with a broken tool name | Tool calls that could not be read | Refused by the provider (error 400) | Provider was busy, asked again | Other failed calls | Answers that Switchyard passed on without their thinking |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No check | anthropic/claude-haiku-5.5 | 41 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| No check | deepseek/deepseek-v4-flash | 56 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| No check | meta-llama/llama-3.1-8b-instruct | 19 | 6 | 0 | 5 | 0 | 0 | 1 | 0 |
| No check | openai/gpt-6-luna | 42 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| No check | openai/gpt-oss-20b | 129 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| No check | qwen/qwen3.8-flash | 56 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Told to double-check | anthropic/claude-haiku-5.5 | 44 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Told to double-check | deepseek/deepseek-v4-flash | 58 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Told to double-check | meta-llama/llama-3.1-8b-instruct | 26 | 3 | 0 | 1 | 0 | 0 | 0 | 0 |
| Told to double-check | openai/gpt-6-luna | 47 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Told to double-check | openai/gpt-oss-20b | 132 | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| Told to double-check | qwen/qwen3.8-flash | 56 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| Switchyard | anthropic/claude-haiku-5.5 | 42 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard | deepseek/deepseek-v4-flash | 59 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard | meta-llama/llama-3.1-8b-instruct | 21 | 5 | 0 | 4 | 0 | 1 | 0 | 0 |
| Switchyard | openai/gpt-6-luna | 44 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard | openai/gpt-oss-20b | 131 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| Switchyard | qwen/qwen3.8-flash | 57 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard with read-back | anthropic/claude-haiku-5.5 | 59 | 0 | 0 | 0 | 0 | 0 | 0 | 14 |
| Switchyard with read-back | deepseek/deepseek-v4-flash | 67 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard with read-back | meta-llama/llama-3.1-8b-instruct | 24 | 6 | 0 | 5 | 0 | 0 | 0 | 0 |
| Switchyard with read-back | openai/gpt-6-luna | 50 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| Switchyard with read-back | openai/gpt-oss-20b | 159 | 0 | 0 | 0 | 0 | 2 | 0 | 4 |
| Switchyard with read-back | qwen/qwen3.8-flash | 69 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard, small model finds claims | all | 27 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| Second model as judge | all | 45 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

