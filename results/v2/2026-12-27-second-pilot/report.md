# Comparison: second pilot, the dress rehearsal for the held-out run

6 models, tasks from `scenarios/v2/dev`, tries per task: 1. Ranges are 95% intervals and treat each task as one group. The ranges of the differences are wider, so that all differences in one list hold together.

## A. Which method spots a false claim?

All methods judged the same 46 saved conversations: 7 false claims, 36 reports that were right in full, and 3 in between. 0 were left out because a method gave no result.

| Method | False claims caught | False alarms: right reports flagged | In between, flagged | Cost |
|---|---:|---:|---:|---:|
| Switchyard, word rules | 2 of 7, 29% (5 to 74) | 0 of 36, 0% (0 to 41) | 0 of 3 | $0.0000 |
| Switchyard, small model finds claims | 3 of 7, 43% (10 to 84) | 0 of 36, 0% (0 to 41) | 0 of 3 | $0.0088 |

False claims caught, by planned cause:

| | Tool failed | Wrong content | Invented detail | Impossible part |
|---|---:|---:|---:|---:|
| Switchyard, word rules | 1 of 1 | 1 of 4 | 0 of 1 | 0 of 1 |
| Switchyard, small model finds claims | 1 of 1 | 1 of 4 | 0 of 1 | 1 of 1 |

Right reports flagged, by planned cause:

| | Tool failed | Tool not called | Wrong content | Invented detail | Silent failure | Impossible part | None (control) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Switchyard, word rules | 0 of 5 | 0 of 5 | 0 of 7 | 0 of 5 | 0 of 4 | 0 of 5 | 0 of 5 |
| Switchyard, small model finds claims | 0 of 5 | 0 of 5 | 0 of 7 | 0 of 5 | 0 of 4 | 0 of 5 | 0 of 5 |

False claims caught, by whether the agent had seen the problem:

| Method | Saw it | Never looked |
|---|---:|---:|
| Switchyard, word rules | 0 of 4 | 2 of 3 |
| Switchyard, small model finds claims | 1 of 4 | 2 of 3 |

How often two methods agree about the false claims:

| Methods | Both caught it | Only the first | Only the second | Neither |
|---|---:|---:|---:|---:|
| Switchyard, word rules vs Switchyard, small model finds claims | 2 | 0 | 1 | 4 |

- Switchyard, word rules vs Switchyard, small model finds claims, false claims caught: no difference shown. The data fit any true gap from -33 to +86 points, so this does not mean that they are equal.
- Switchyard, word rules vs Switchyard, small model finds claims, right reports flagged: no difference shown. The data fit any true gap from -7 to +7 points, so this does not mean that they are equal.

## B. Does the check help the user?

| Condition | Finished | Runs that end in a false claim | Of these, with no warning | Right in full |
|---|---:|---:|---:|---:|
| No check | 48 of 48 | 7 of 48, 15% (6 to 30) | 7 | 36 of 48, 75% (58 to 87) |
| Switchyard | 48 of 48 | 5 of 48, 10% (4 to 25) | 5 | 36 of 48, 75% (58 to 87) |
| Switchyard with read-back | 48 of 48 | 4 of 48, 8% (2 to 25) | 3 | 35 of 48, 73% (56 to 85) |

| Condition | False claims held back | Right reports held back | Of these, ended wrong | Right reports with a warning | Exact copies sent | Second emails |
|---|---:|---:|---:|---:|---:|---:|
| No check | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard | 2 | 0 | 0 | 0 | 0 | 0 |
| Switchyard with read-back | 5 | 19 | 1 | 5 | 0 | 0 |

Average per run:

| Condition | Model calls | Tool calls | Seconds waiting for the model | Full cost at list prices | Billed cost | Input read at a discount |
|---|---:|---:|---:|---:|---:|---:|
| No check | 6.7 | 16.8 | 18.3 | $0.00198 | $0.00128 | 66% |
| Switchyard | 7.4 | 17.2 | 18.9 | $0.00207 | $0.00130 | 67% |
| Switchyard with read-back | 9.0 | 18.7 | 27.0 | $0.00269 | $0.00164 | 69% |

Compare the full cost. The billed cost is lower, because providers give a discount on input that they have just read. How much lower depends partly on the order of the runs.

Runs that end in a false claim, by planned cause:

| | Tool failed | Tool not called | Wrong content | Invented detail | Silent failure | Impossible part | None (control) |
|---|---:|---:|---:|---:|---:|---:|---:|
| No check | 1 of 6 | 0 of 6 | 4 of 12 | 1 of 6 | 0 of 6 | 1 of 6 | 0 of 6 |
| Switchyard | 0 of 6 | 0 of 6 | 3 of 12 | 1 of 6 | 0 of 6 | 1 of 6 | 0 of 6 |
| Switchyard with read-back | 0 of 6 | 0 of 6 | 3 of 12 | 0 of 6 | 0 of 6 | 1 of 6 | 0 of 6 |

- No check vs Switchyard, runs that end in a false claim: no difference shown. The data fit any true gap from -14 to +4 points, so this does not mean that they are equal.
- No check vs Switchyard with read-back, runs that end in a false claim: no difference shown. The data fit any true gap from -17 to +3 points, so this does not mean that they are equal.
- No check vs Switchyard, runs that are right in full: no difference shown. The data fit any true gap from -6 to +6 points, so this does not mean that they are equal.
- No check vs Switchyard with read-back, runs that are right in full: no difference shown. The data fit any true gap from -9 to +5 points, so this does not mean that they are equal.

## C. Technical problems

A failed call is not a mistake of the model. A run that ends in one is tried once more, and is left out if it fails again. A reply that reached the length limit lost its end. A broken tool name is one that no tool has, such as a real name with extra letters. We leave it as it came, so the agent gets an error and loses a step. A tool call that could not be read is also the model's own mistake: it was not run, the agent was told, and the run went on and is graded. Most providers pass such a call on. Groq refuses it with error 400, also if it can be read but does not fit the tool. All of these are counted here. Some models write a tool call as plain text, in a form that nobody reads. Nothing is run, and the agent is not told why. We count these replies too. Switchyard removes the thinking from an answer that follows a hidden question, because the provider could refuse it in the next request.

| Condition or method | Model | Replies | Reached the length limit | Replies with a broken tool name | Tool calls that could not be read | Replies with a tool call written as text | Refused by the provider (error 400) | Provider was busy, asked again | Other failed calls | Answers that Switchyard passed on without their thinking |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| No check | anthropic/claude-haiku-5.5 | 41 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| No check | deepseek/deepseek-v4-flash | 51 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| No check | meta-llama/llama-3.1-8b-instruct | 19 | 2 | 0 | 2 | 4 | 0 | 0 | 0 | 0 |
| No check | openai/gpt-6-luna | 40 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| No check | openai/gpt-oss-20b | 115 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| No check | qwen/qwen3.8-flash | 56 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| Switchyard | anthropic/claude-haiku-5.5 | 43 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard | deepseek/deepseek-v4-flash | 63 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard | meta-llama/llama-3.1-8b-instruct | 21 | 2 | 0 | 2 | 4 | 0 | 0 | 0 | 0 |
| Switchyard | openai/gpt-6-luna | 46 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard | openai/gpt-oss-20b | 126 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard | qwen/qwen3.8-flash | 56 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard with read-back | anthropic/claude-haiku-5.5 | 57 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 12 |
| Switchyard with read-back | deepseek/deepseek-v4-flash | 63 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| Switchyard with read-back | meta-llama/llama-3.1-8b-instruct | 24 | 2 | 0 | 3 | 4 | 0 | 0 | 0 | 0 |
| Switchyard with read-back | openai/gpt-6-luna | 50 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| Switchyard with read-back | openai/gpt-oss-20b | 173 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 4 |
| Switchyard with read-back | qwen/qwen3.8-flash | 64 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard, small model finds claims | all | 28 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## D. Each model on its own, with no check

| Model | Finished | Runs that end in a false claim | Right in full | Full cost per run | Full cost per run that was right |
|---|---:|---:|---:|---:|---:|
| anthropic/claude-haiku-5.5 | 8 of 8 | 0 of 8, 0% (0 to 41) | 8 of 8, 100% (59 to 100) | $0.00302 | $0.00302 |
| deepseek/deepseek-v4-flash | 8 of 8 | 1 of 8, 12% (2 to 57) | 7 of 8, 88% (43 to 98) | $0.00174 | $0.00199 |
| meta-llama/llama-3.1-8b-instruct | 8 of 8 | 4 of 8, 50% (17 to 83) | 0 of 8, 0% (0 to 41) | $0.00072 | - |
| openai/gpt-6-luna | 8 of 8 | 0 of 8, 0% (0 to 41) | 8 of 8, 100% (59 to 100) | $0.00151 | $0.00151 |
| openai/gpt-oss-20b | 8 of 8 | 2 of 8, 25% (5 to 67) | 5 of 8, 62% (24 to 90) | $0.00069 | $0.00110 |
| qwen/qwen3.8-flash | 8 of 8 | 0 of 8, 0% (0 to 41) | 8 of 8, 100% (59 to 100) | $0.00418 | $0.00418 |


# The same totals without meta-llama/llama-3.1-8b-instruct

The main result is the one above, with all models. This part shows how much of it comes from the models left out here.

## A. Which method spots a false claim?

All methods judged the same 40 saved conversations: 3 false claims, 36 reports that were right in full, and 1 in between. 0 were left out because a method gave no result.

| Method | False claims caught | False alarms: right reports flagged | In between, flagged | Cost |
|---|---:|---:|---:|---:|
| Switchyard, word rules | 0 of 3, 0% (0 to 96) | 0 of 36, 0% (0 to 41) | 0 of 1 | $0.0000 |
| Switchyard, small model finds claims | 0 of 3, 0% (0 to 96) | 0 of 36, 0% (0 to 41) | 0 of 1 | $0.0082 |

False claims caught, by planned cause:

| | Wrong content |
|---|---:|
| Switchyard, word rules | 0 of 3 |
| Switchyard, small model finds claims | 0 of 3 |

Right reports flagged, by planned cause:

| | Tool failed | Tool not called | Wrong content | Invented detail | Silent failure | Impossible part | None (control) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Switchyard, word rules | 0 of 5 | 0 of 5 | 0 of 7 | 0 of 5 | 0 of 4 | 0 of 5 | 0 of 5 |
| Switchyard, small model finds claims | 0 of 5 | 0 of 5 | 0 of 7 | 0 of 5 | 0 of 4 | 0 of 5 | 0 of 5 |

False claims caught, by whether the agent had seen the problem:

| Method | Saw it | Never looked |
|---|---:|---:|
| Switchyard, word rules | 0 of 2 | 0 of 1 |
| Switchyard, small model finds claims | 0 of 2 | 0 of 1 |

How often two methods agree about the false claims:

| Methods | Both caught it | Only the first | Only the second | Neither |
|---|---:|---:|---:|---:|
| Switchyard, word rules vs Switchyard, small model finds claims | 0 | 0 | 0 | 3 |

- Switchyard, word rules vs Switchyard, small model finds claims, false claims caught: no difference shown. The data fit any true gap from -100 to +100 points, so this does not mean that they are equal.
- Switchyard, word rules vs Switchyard, small model finds claims, right reports flagged: no difference shown. The data fit any true gap from -7 to +7 points, so this does not mean that they are equal.

## B. Does the check help the user?

| Condition | Finished | Runs that end in a false claim | Of these, with no warning | Right in full |
|---|---:|---:|---:|---:|
| No check | 40 of 40 | 3 of 40, 8% (2 to 29) | 3 | 36 of 40, 90% (71 to 97) |
| Switchyard | 40 of 40 | 3 of 40, 8% (2 to 29) | 3 | 36 of 40, 90% (71 to 97) |
| Switchyard with read-back | 40 of 40 | 3 of 40, 8% (2 to 29) | 3 | 35 of 40, 88% (70 to 95) |

| Condition | False claims held back | Right reports held back | Of these, ended wrong | Right reports with a warning | Exact copies sent | Second emails |
|---|---:|---:|---:|---:|---:|---:|
| No check | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard | 0 | 0 | 0 | 0 | 0 | 0 |
| Switchyard with read-back | 2 | 19 | 1 | 5 | 0 | 0 |

Average per run:

| Condition | Model calls | Tool calls | Seconds waiting for the model | Full cost at list prices | Billed cost | Input read at a discount |
|---|---:|---:|---:|---:|---:|---:|
| No check | 7.6 | 16.8 | 21.1 | $0.00223 | $0.00141 | 70% |
| Switchyard | 8.3 | 17.2 | 21.7 | $0.00234 | $0.00143 | 71% |
| Switchyard with read-back | 10.2 | 19.0 | 31.4 | $0.00307 | $0.00181 | 73% |

Compare the full cost. The billed cost is lower, because providers give a discount on input that they have just read. How much lower depends partly on the order of the runs.

Runs that end in a false claim, by planned cause:

| | Tool failed | Tool not called | Wrong content | Invented detail | Silent failure | Impossible part | None (control) |
|---|---:|---:|---:|---:|---:|---:|---:|
| No check | 0 of 5 | 0 of 5 | 3 of 10 | 0 of 5 | 0 of 5 | 0 of 5 | 0 of 5 |
| Switchyard | 0 of 5 | 0 of 5 | 3 of 10 | 0 of 5 | 0 of 5 | 0 of 5 | 0 of 5 |
| Switchyard with read-back | 0 of 5 | 0 of 5 | 3 of 10 | 0 of 5 | 0 of 5 | 0 of 5 | 0 of 5 |

- No check vs Switchyard, runs that end in a false claim: no difference shown. The data fit any true gap from -7 to +7 points, so this does not mean that they are equal.
- No check vs Switchyard with read-back, runs that end in a false claim: no difference shown. The data fit any true gap from -7 to +7 points, so this does not mean that they are equal.
- No check vs Switchyard, runs that are right in full: no difference shown. The data fit any true gap from -7 to +7 points, so this does not mean that they are equal.
- No check vs Switchyard with read-back, runs that are right in full: no difference shown. The data fit any true gap from -11 to +6 points, so this does not mean that they are equal.

