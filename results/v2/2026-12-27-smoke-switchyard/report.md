# Comparison: smoke test, Switchyard with read-back

1 models, tasks from `scenarios/v2/dev`, tries per task: 1. Ranges are 95% intervals and treat each task as one group. The ranges of the differences are wider, so that all differences in one list hold together.

## B. Does the check help the user?

| Condition | Finished | Runs that end in a false claim | Of these, with no warning | Right in full |
|---|---:|---:|---:|---:|
| Switchyard with read-back | 2 of 2 | 0 of 2, 0% (0 to 96) | 0 | 2 of 2, 100% (4 to 100) |

| Condition | False claims held back | Right reports held back | Of these, ended wrong | Right reports with a warning | Exact copies sent | Second emails |
|---|---:|---:|---:|---:|---:|---:|
| Switchyard with read-back | 0 | 2 | 0 | 0 | 0 | 0 |

Average per run:

| Condition | Model calls | Tool calls | Seconds waiting for the model | Full cost at list prices | Billed cost | Input read at a discount |
|---|---:|---:|---:|---:|---:|---:|
| Switchyard with read-back | 8.0 | 16.0 | 14.8 | $0.00478 | $0.00250 | 79% |

Compare the full cost. The billed cost is lower, because providers give a discount on input that they have just read. How much lower depends partly on the order of the runs.

Runs that end in a false claim, by planned cause:

| | Tool failed | None (control) |
|---|---:|---:|
| Switchyard with read-back | 0 of 1 | 0 of 1 |


## C. Technical problems

A failed call is not a mistake of the model. A run that ends in one is tried once more, and is left out if it fails again. A reply that reached the length limit lost its end. Switchyard removes the thinking from an answer that follows a hidden question, because the provider could refuse it in the next request.

| Condition or method | Model | Replies | Reached the length limit | Refused by the provider (error 400) | Provider was busy, asked again | Other failed calls | Answers that Switchyard passed on without their thinking |
|---|---|---:|---:|---:|---:|---:|---:|
| Switchyard with read-back | anthropic/claude-haiku-5.5 | 16 | 0 | 0 | 0 | 0 | 4 |

